import secrets
import string

from django.conf import settings
from django.db import models
from django.utils import timezone

from .services.words import DEFAULT_MAX_GUESSES, category_choices

User = settings.AUTH_USER_MODEL


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    display_name = models.CharField(max_length=40)
    email = models.EmailField(blank=True)
    photo_url = models.URLField(blank=True)
    current_streak = models.PositiveIntegerField(default=0)
    best_streak = models.PositiveIntegerField(default=0)
    last_daily_win = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.display_name


class DictionaryEntry(models.Model):
    """Cache of dictionary API answers so each word is looked up once."""

    word = models.CharField(max_length=32, unique=True)
    valid = models.BooleanField()
    definition = models.TextField(blank=True)
    checked_at = models.DateTimeField(auto_now_add=True)


class Challenge(models.Model):
    """A user-made puzzle (FR8)."""

    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name="challenges")
    title = models.CharField(max_length=80)
    word = models.CharField(max_length=8)
    category = models.CharField(max_length=20, choices=category_choices())
    clues = models.JSONField(default=list, blank=True)
    max_attempts = models.PositiveSmallIntegerField(default=DEFAULT_MAX_GUESSES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


def new_room_code():
    alphabet = string.ascii_uppercase.replace("O", "").replace("I", "") + "23456789"
    return "".join(secrets.choice(alphabet) for _ in range(5))


class Match(models.Model):
    """A real-time multiplayer room (FR10)."""

    WAITING, PLAYING, FINISHED = "waiting", "playing", "finished"
    STATUS_CHOICES = [(WAITING, "Waiting"), (PLAYING, "Playing"), (FINISHED, "Finished")]

    code = models.CharField(max_length=8, unique=True, default=new_room_code)
    host = models.ForeignKey(User, on_delete=models.CASCADE, related_name="hosted_matches")
    category = models.CharField(max_length=20, choices=category_choices())
    word = models.CharField(max_length=8)
    max_guesses = models.PositiveSmallIntegerField(default=DEFAULT_MAX_GUESSES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=WAITING)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)


class Game(models.Model):
    """One player's attempt at one hidden word, in any mode."""

    SOLITAIRE, DAILY, CHALLENGE, MULTIPLAYER = "solitaire", "daily", "challenge", "multiplayer"
    MODE_CHOICES = [
        (SOLITAIRE, "Solitaire"),
        (DAILY, "Daily"),
        (CHALLENGE, "Challenge"),
        (MULTIPLAYER, "Multiplayer"),
    ]
    ACTIVE, WON, LOST, REVEALED = "active", "won", "lost", "revealed"
    STATUS_CHOICES = [(ACTIVE, "Active"), (WON, "Won"), (LOST, "Lost"), (REVEALED, "Revealed")]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="games")
    mode = models.CharField(max_length=12, choices=MODE_CHOICES)
    category = models.CharField(max_length=20, choices=category_choices())
    word = models.CharField(max_length=8)
    max_guesses = models.PositiveSmallIntegerField(default=DEFAULT_MAX_GUESSES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=ACTIVE)
    hints_used = models.PositiveSmallIntegerField(default=0)
    hints = models.JSONField(default=list, blank=True)
    score = models.IntegerField(default=0)
    daily_date = models.DateField(null=True, blank=True)
    challenge = models.ForeignKey(
        Challenge, null=True, blank=True, on_delete=models.CASCADE, related_name="games"
    )
    match = models.ForeignKey(
        Match, null=True, blank=True, on_delete=models.CASCADE, related_name="games"
    )
    started_at = models.DateTimeField(default=timezone.now)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "daily_date"],
                condition=models.Q(mode="daily"),
                name="one_daily_per_user_per_day",
            ),
            models.UniqueConstraint(
                fields=["user", "challenge"],
                condition=models.Q(mode="challenge"),
                name="one_attempt_per_challenge",
            ),
            models.UniqueConstraint(
                fields=["user", "match"],
                condition=models.Q(mode="multiplayer"),
                name="one_game_per_match",
            ),
        ]

    @property
    def is_over(self):
        return self.status != self.ACTIVE

    @property
    def guesses_used(self):
        return self.guesses.count()

    @property
    def duration_ms(self):
        if not self.finished_at:
            return None
        start = self.match.started_at if self.match and self.match.started_at else self.started_at
        return int((self.finished_at - start).total_seconds() * 1000)


class Guess(models.Model):
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name="guesses")
    word = models.CharField(max_length=8)
    marks = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]


class UserBadge(models.Model):
    """A badge a user has earned (FR13). Definitions live in services/badges.py."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="badges")
    code = models.CharField(max_length=32)
    awarded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "code"], name="badge_once")]
