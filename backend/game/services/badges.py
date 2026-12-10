"""Badge definitions and award rules (FR13).

Badges are checked after every finished game and every published challenge.
Each rule is a small function so adding a badge is one entry in BADGES.
"""
from django.db.models import Sum

BADGES = {
    "first_win": ("First Word", "Solve your first puzzle."),
    "sharpshooter": ("Sharpshooter", "Solve a puzzle in 3 guesses or fewer without hints."),
    "streak_3": ("Hot Streak", "Win the daily puzzle 3 days in a row."),
    "streak_7": ("Week Warrior", "Win the daily puzzle 7 days in a row."),
    "wordsmith": ("Wordsmith", "Win 25 puzzles in any mode."),
    "challenger": ("Challenger", "Complete someone else's challenge."),
    "challenge_master": ("Challenge Master", "Complete 10 challenges."),
    "creator": ("Puzzle Maker", "Publish your first challenge."),
    "race_winner": ("Race Winner", "Finish first in a multiplayer match."),
    "bison_legend": ("Bison Legend", "Earn 1,000 total points."),
}


def badge_payload(code, awarded_at=None):
    name, description = BADGES[code]
    data = {"code": code, "name": name, "description": description}
    if awarded_at is not None:
        data["awarded_at"] = awarded_at
    return data


def _award(user, code, earned):
    from ..models import UserBadge

    if code in earned:
        return None
    UserBadge.objects.create(user=user, code=code)
    earned.add(code)
    return code


def check_after_game(game):
    """Return the list of badge codes newly awarded for this finished game."""
    from ..models import Game

    user = game.user
    earned = set(user.badges.values_list("code", flat=True))
    new = []
    wins = Game.objects.filter(user=user, status=Game.WON)

    if game.status == Game.WON:
        new.append(_award(user, "first_win", earned))
        if game.guesses_used <= 3 and game.hints_used == 0:
            new.append(_award(user, "sharpshooter", earned))
        if wins.count() >= 25:
            new.append(_award(user, "wordsmith", earned))
        if game.mode == Game.CHALLENGE:
            new.append(_award(user, "challenger", earned))
            if wins.filter(mode=Game.CHALLENGE).count() >= 10:
                new.append(_award(user, "challenge_master", earned))

    streak = user.profile.current_streak
    if streak >= 3:
        new.append(_award(user, "streak_3", earned))
    if streak >= 7:
        new.append(_award(user, "streak_7", earned))

    total = Game.objects.filter(user=user).aggregate(total=Sum("score"))["total"] or 0
    if total >= 1000:
        new.append(_award(user, "bison_legend", earned))

    return [code for code in new if code]


def check_after_challenge_created(user):
    earned = set(user.badges.values_list("code", flat=True))
    code = _award(user, "creator", earned)
    return [code] if code else []


def award_race_winner(user):
    earned = set(user.badges.values_list("code", flat=True))
    code = _award(user, "race_winner", earned)
    return [code] if code else []
