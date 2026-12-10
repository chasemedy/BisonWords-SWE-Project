"""Real-time multiplayer rooms (FR10, FR11).

Flow: a host creates a room and shares its 5-character code, friends join,
the host starts the race, and everyone gets the same hidden word. Guesses go
through the normal guess endpoint; after each one the room's standings are
pushed to every connected player over a websocket.

Ranking: solvers first, ordered by fewest guesses and then fastest time.
Players who did not solve come after, ordered by how far they got.
"""
import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.utils import timezone

from . import badges, gameplay
from .gameplay import PARTICIPATION_BONUS, PLACEMENT_BONUS
from .words import random_word

logger = logging.getLogger(__name__)
MAX_PLAYERS = 8


def group_name(code):
    return f"match_{code}"


def create_match(host, category):
    from ..models import Match

    match = Match.objects.create(host=host, category=category, word=random_word(category))
    join_match(match, host)
    return match


def join_match(match, user):
    from ..models import Game

    if match.games.filter(user=user).exists():
        return match.games.get(user=user)
    if match.status != match.WAITING:
        raise gameplay.GameError("This race has already started.", "already_started")
    if match.games.count() >= MAX_PLAYERS:
        raise gameplay.GameError("This room is full.", "room_full")
    game = Game.objects.create(
        user=user,
        mode=Game.MULTIPLAYER,
        category=match.category,
        word=match.word,
        max_guesses=match.max_guesses,
        match=match,
    )
    broadcast(match)
    return game


def start_match(match, user):
    if match.host_id != user.id:
        raise gameplay.GameError("Only the host can start the race.", "not_host")
    if match.status != match.WAITING:
        raise gameplay.GameError("This race has already started.", "already_started")
    now = timezone.now()
    match.status = match.PLAYING
    match.started_at = now
    match.save(update_fields=["status", "started_at"])
    # Everyone's clock starts together.
    match.games.update(started_at=now)
    broadcast(match)
    return match


def standings(match):
    from ..models import Game

    rows = []
    for game in match.games.select_related("user__profile"):
        used = game.guesses.count()
        best_correct = 0
        for guess in game.guesses.all():
            best_correct = max(best_correct, guess.marks.count("correct"))
        rows.append(
            {
                "user_id": game.user_id,
                "display_name": game.user.profile.display_name,
                "guesses_used": used,
                "best_correct": best_correct,
                "status": game.status,
                "solved": game.status == Game.WON,
                "finished": game.is_over,
                "time_ms": game.duration_ms,
                "score": game.score if match.status == match.FINISHED else None,
                # Show each row's colors, never the letters, so nobody can copy.
                "marks": [g.marks for g in game.guesses.all()],
            }
        )

    def sort_key(row):
        if row["solved"]:
            return (0, row["guesses_used"], row["time_ms"] or 0)
        return (1, -row["best_correct"], row["guesses_used"])

    rows.sort(key=sort_key)
    for i, row in enumerate(rows, start=1):
        row["place"] = i
    return rows


def match_state(match):
    data = {
        "code": match.code,
        "host_id": match.host_id,
        "category": match.category,
        "category_label": gameplay.category_label(match.category),
        "word_length": len(match.word),
        "max_guesses": match.max_guesses,
        "status": match.status,
        "started_at": match.started_at.isoformat() if match.started_at else None,
        "players": standings(match),
    }
    if match.status == match.FINISHED:
        data["word"] = match.word
    return data


def _award_placements(match):
    """Add placement bonuses once every player is done."""
    rows = standings(match)
    new_badges = []
    for row in rows:
        game = match.games.get(user_id=row["user_id"])
        if row["solved"]:
            idx = row["place"] - 1
            bonus = PLACEMENT_BONUS[idx] if idx < len(PLACEMENT_BONUS) else PARTICIPATION_BONUS
            game.score += bonus
            game.save(update_fields=["score"])
            if row["place"] == 1 and len(rows) > 1:
                for code in badges.award_race_winner(game.user):
                    new_badges.append((game.user_id, code))
    return new_badges


def after_player_move(match_id, user_id):
    """Close the match when everyone is done. Returns badges earned by user_id."""
    from ..models import Match

    with transaction.atomic():
        match = Match.objects.select_for_update().get(pk=match_id)
        new_badges = []
        if match.status == match.PLAYING and all(g.is_over for g in match.games.all()):
            match.status = match.FINISHED
            match.finished_at = timezone.now()
            match.save(update_fields=["status", "finished_at"])
            new_badges = _award_placements(match)
    broadcast(match)
    return [code for uid, code in new_badges if uid == user_id]


def broadcast(match):
    layer = get_channel_layer()
    if layer is None:
        return
    try:
        async_to_sync(layer.group_send)(
            group_name(match.code), {"type": "match.state", "state": match_state(match)}
        )
    except Exception:  # a broken socket layer must never break gameplay
        logger.exception("Could not broadcast match %s", match.code)
