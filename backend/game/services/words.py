"""Word banks for each category.

Answers are drawn from these lists. Every word in every list is also accepted
as a guess without a dictionary lookup, which saves API calls on common words.
Keep entries uppercase, letters only, 4 to 8 characters.
"""
import hashlib
import random
from datetime import date

CATEGORIES = {
    "general": {
        "label": "General Knowledge",
        "words": [
            "PLANET", "OCEAN", "BRAIN", "CLOCK", "RIVER", "SPARK", "BRIDGE",
            "CASTLE", "MAGNET", "GARDEN", "WINTER", "ISLAND", "SILVER", "PUZZLE",
            "COMET", "FOREST", "LEMON", "ORBIT", "PRISM", "TIGER", "CANDLE",
            "MARBLE", "VOLCANO", "CRYSTAL", "LIBRARY", "COMPASS", "THUNDER",
            "QUARTZ", "ANCHOR", "BREEZE", "STONE", "LIGHT", "WATER", "HONEY",
        ],
    },
    "music": {
        "label": "Music",
        "words": [
            "TEMPO", "CHORD", "RHYTHM", "LYRIC", "VERSE", "CHORUS", "BASS",
            "DRUMS", "PIANO", "GUITAR", "MELODY", "TENOR", "OCTAVE", "JAZZ",
            "BLUES", "GOSPEL", "SOUL", "FUNK", "SAMPLE", "REMIX", "ALBUM",
            "STUDIO", "SINGLE", "TRUMPET", "VIOLIN", "HARMONY", "BALLAD",
            "SOPRANO", "BRASS", "ENCORE",
        ],
    },
    "movies": {
        "label": "Movies",
        "words": [
            "SCENE", "ACTOR", "SCRIPT", "SEQUEL", "CAMERA", "DRAMA", "COMEDY",
            "THRILLER", "STUDIO", "CINEMA", "POSTER", "TRAILER", "CAMEO",
            "VILLAIN", "HERO", "PLOT", "FRAME", "REEL", "PREMIERE", "STUNT",
            "EDITOR", "CASTING", "MONTAGE", "TICKET", "POPCORN",
        ],
    },
    "sports": {
        "label": "Sports",
        "words": [
            "COURT", "FIELD", "GOAL", "PITCH", "SLAM", "DUNK", "RALLY",
            "SPRINT", "RELAY", "HURDLE", "TACKLE", "PUNT", "SERVE", "VOLLEY",
            "COACH", "SCORE", "TROPHY", "MEDAL", "ARENA", "LEAGUE", "DRAFT",
            "INNING", "STRIKE", "TOUCH", "REBOUND", "STADIUM", "OVERTIME",
            "DRIBBLE", "PLAYOFF",
        ],
    },
    "howard": {
        "label": "Howard University Trivia",
        "words": [
            "BISON", "YARD", "MECCA", "HILLTOP", "CAPSTONE", "FOUNDERS",
            "CHAPEL", "LEGACY", "ALUMNI", "SCHOLAR", "GREEK", "STEP",
            "MARCHING", "CAMPUS", "TRUTH", "SERVICE", "LAWYER", "NURSING",
            "DENTIST", "PHARMACY", "BAND", "PRIDE",
        ],
    },
}

DEFAULT_MAX_GUESSES = 6
MIN_LENGTH = 4
MAX_LENGTH = 8


def category_choices():
    return [(key, value["label"]) for key, value in CATEGORIES.items()]


def is_valid_category(key):
    return key in CATEGORIES


def words_for(category):
    return CATEGORIES[category]["words"]


def all_known_words():
    known = set()
    for value in CATEGORIES.values():
        known.update(value["words"])
    return known


def random_word(category, rng=None):
    rng = rng or random
    return rng.choice(words_for(category))


def daily_pick(day: date):
    """Return (category, word) for a given day, the same for every player.

    Uses a hash of the ISO date so the order is stable but not guessable from
    the day of the year.
    """
    pool = []
    for key in sorted(CATEGORIES):
        pool.extend((key, word) for word in CATEGORIES[key]["words"])
    digest = hashlib.sha256(f"bisonwords:{day.isoformat()}".encode()).hexdigest()
    return pool[int(digest, 16) % len(pool)]
