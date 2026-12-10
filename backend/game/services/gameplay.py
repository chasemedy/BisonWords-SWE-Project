"""Rules for playing a game: guesses, hints, reveals, scoring, streaks.

Views stay thin and call into here, so these rules can be unit tested without
HTTP. Every function that changes a game runs inside a transaction.
"""
import random
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from . import badges, dictionary
from .feedback import CORRECT, score_guess
from .words import CATEGORIES

BASE_WIN_POINTS = 100
POINTS_PER_SPARE_GUESS = 15
HINT_COST = 20
REVEAL_PENALTY = -10
MIN_WIN_POINTS = 10
MAX_HINTS = 3
PLACEMENT_BONUS = [50, 30, 15]
PARTICIPATION_BONUS = 5


class GameError(Exception):
    """A rule violation the player should see, e.g. a guess of the wrong length."""

    def __init__(self, message, code="invalid"):
        super().__init__(message)
        self.message = message
        self.code = code


def win_score(game, guesses_used):
    spare = max(game.max_guesses - guesses_used, 0)
    raw = BASE_WIN_POINTS + POINTS_PER_SPARE_GUESS * spare - HINT_COST * game.hints_used
    return max(raw, MIN_WIN_POINTS)


def _finish(game, status):
    from ..models import Game

    game.status = status
    game.finished_at = timezone.now()
    if status == Game.WON:
        game.score = win_score(game, game.guesses.count())
    elif status == Game.REVEALED:
        game.score = REVEAL_PENALTY
    else:
        game.score = 0
    game.save()

    if game.mode == Game.DAILY:
        _update_streak(game)

    return badges.check_after_game(game)


def _update_streak(game):
    from ..models import Game

    profile = game.user.profile
    day = game.daily_date
    if game.status == Game.WON:
        if profile.last_daily_win == day - timedelta(days=1):
            profile.current_streak += 1
        elif profile.last_daily_win != day:
            profile.current_streak = 1
        profile.last_daily_win = day
        profile.best_streak = max(profile.best_streak, profile.current_streak)
    else:
        profile.current_streak = 0
    profile.save()


def submit_guess(game, raw_word):
    """Validate and record a guess. Returns (guess, new_badge_codes)."""
    from ..models import Game, Guess

    word = (raw_word or "").strip().upper()

    with transaction.atomic():
        game = Game.objects.select_for_update().get(pk=game.pk)
        if game.is_over:
            raise GameError("This game is already over.", "game_over")
        if game.match and game.match.status != game.match.PLAYING:
            raise GameError("The match has not started yet.", "not_started")
        if not word.isalpha():
            raise GameError("Guesses can only contain letters.")
        if len(word) != len(game.word):
            raise GameError(f"Guess must be {len(game.word)} letters.", "wrong_length")
        if word != game.word and not dictionary.is_valid_guess(word):
            raise GameError(f"{word} is not in the dictionary.", "not_a_word")

        marks = score_guess(word, game.word)
        guess = Guess.objects.create(game=game, word=word, marks=marks)

        new_badges = []
        if all(m == CORRECT for m in marks):
            new_badges = _finish(game, Game.WON)
        elif game.guesses.count() >= game.max_guesses:
            new_badges = _finish(game, Game.LOST)

    if game.match_id:
        from . import matches

        new_badges += matches.after_player_move(game.match_id, game.user_id)

    return guess, new_badges


def _hidden_positions(game):
    """Positions the player has not yet nailed and no hint has given away."""
    solved = set()
    for guess in game.guesses.all():
        solved.update(i for i, m in enumerate(guess.marks) if m == CORRECT)
    for hint in game.hints:
        if hint.get("position") is not None:
            solved.add(hint["position"])
    return [i for i in range(len(game.word)) if i not in solved]


def take_hint(game, rng=None):
    """Give the next hint and charge for it (FR6)."""
    from ..models import Game

    rng = rng or random
    with transaction.atomic():
        game = Game.objects.select_for_update().get(pk=game.pk)
        if game.is_over:
            raise GameError("This game is already over.", "game_over")
        if game.mode == Game.MULTIPLAYER:
            raise GameError("Hints are turned off in multiplayer.", "no_hints")
        if game.hints_used >= MAX_HINTS:
            raise GameError("No hints left for this puzzle.", "no_hints")

        hint = None
        n = game.hints_used

        # Challenge clues written by the creator come first.
        clues = game.challenge.clues if game.challenge else []
        if n < len(clues):
            hint = {"kind": "clue", "text": clues[n]}
        elif n == len(clues) and not any(h["kind"] == "definition" for h in game.hints):
            definition = dictionary.definition_for(game.word)
            if definition:
                hint = {"kind": "definition", "text": definition}

        if hint is None:
            hidden = _hidden_positions(game)
            if len(hidden) <= 1:
                raise GameError("You're one letter away. No more hints.", "no_hints")
            pos = rng.choice(hidden)
            hint = {
                "kind": "letter",
                "position": pos,
                "letter": game.word[pos],
                "text": f"Letter {pos + 1} is {game.word[pos]}.",
            }

        game.hints = [*game.hints, hint]
        game.hints_used += 1
        game.save(update_fields=["hints", "hints_used"])
    return hint


def reveal(game):
    """Show the answer and end the game with a penalty (FR7)."""
    from ..models import Game

    with transaction.atomic():
        game = Game.objects.select_for_update().get(pk=game.pk)
        if game.is_over:
            raise GameError("This game is already over.", "game_over")
        if game.mode == Game.MULTIPLAYER:
            raise GameError("You can't reveal the answer in a race.", "no_reveal")
        new_badges = _finish(game, Game.REVEALED)
    return game, new_badges


def category_label(key):
    return CATEGORIES[key]["label"]
