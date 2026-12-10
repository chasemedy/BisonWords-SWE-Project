"""Turn models into JSON. The hidden word is only included once a game ends."""
from rest_framework import serializers

from .models import Challenge, Game
from .services.badges import badge_payload
from .services.feedback import letter_states
from .services.words import CATEGORIES, DEFAULT_MAX_GUESSES, MAX_LENGTH, MIN_LENGTH


def badges_json(codes):
    return [badge_payload(code) for code in codes]


def game_json(game, new_badges=None):
    guesses = list(game.guesses.all())
    data = {
        "id": game.id,
        "mode": game.mode,
        "category": game.category,
        "category_label": CATEGORIES[game.category]["label"],
        "word_length": len(game.word),
        "max_guesses": game.max_guesses,
        "status": game.status,
        "guesses": [{"word": g.word, "marks": g.marks} for g in guesses],
        "letters": letter_states([(g.word, g.marks) for g in guesses]),
        "hints": game.hints,
        "hints_used": game.hints_used,
        "score": game.score,
        "daily_date": game.daily_date,
        "challenge_id": game.challenge_id,
        "match_code": game.match.code if game.match_id else None,
        "started_at": game.started_at,
        "finished_at": game.finished_at,
    }
    if game.challenge_id:
        data["challenge_title"] = game.challenge.title
    if game.is_over:
        data["word"] = game.word
    if new_badges:
        data["new_badges"] = badges_json(new_badges)
    return data


def challenge_json(challenge, user=None):
    games = challenge.games.all()
    data = {
        "id": challenge.id,
        "title": challenge.title,
        "category": challenge.category,
        "category_label": CATEGORIES[challenge.category]["label"],
        "word_length": len(challenge.word),
        "max_attempts": challenge.max_attempts,
        "clue_count": len(challenge.clues),
        "creator": challenge.creator.profile.display_name,
        "creator_id": challenge.creator_id,
        "created_at": challenge.created_at,
        "plays": games.count(),
        "solves": games.filter(status=Game.WON).count(),
    }
    if user is not None:
        mine = games.filter(user=user).first()
        data["my_game_id"] = mine.id if mine else None
        data["my_status"] = mine.status if mine else None
        data["is_creator"] = challenge.creator_id == user.id
        if data["is_creator"]:
            data["word"] = challenge.word
            data["clues"] = challenge.clues
    return data


class ChallengeCreateSerializer(serializers.ModelSerializer):
    clues = serializers.ListField(
        child=serializers.CharField(max_length=140, allow_blank=True), required=False, max_length=3
    )
    max_attempts = serializers.IntegerField(
        min_value=3, max_value=10, required=False, default=DEFAULT_MAX_GUESSES
    )

    class Meta:
        model = Challenge
        fields = ["title", "word", "category", "clues", "max_attempts"]

    def validate_word(self, value):
        word = value.strip().upper()
        if not word.isalpha():
            raise serializers.ValidationError("The secret word can only contain letters.")
        if not MIN_LENGTH <= len(word) <= MAX_LENGTH:
            raise serializers.ValidationError(
                f"The secret word must be {MIN_LENGTH} to {MAX_LENGTH} letters."
            )
        return word

    def validate_clues(self, value):
        return [c.strip() for c in value if c.strip()]

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Give your challenge a title.")
        return value
