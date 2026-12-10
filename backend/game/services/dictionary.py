"""Third-party dictionary API wrapper (FR4).

Uses the Free Dictionary API (https://dictionaryapi.dev), which needs no key.
A 200 response means the word exists; a 404 means it does not. Results are
cached in the database so each word costs at most one network call.

Tests replace `fetch_entry` with a fake so the suite never hits the network.
"""
import logging
from dataclasses import dataclass

import requests
from django.conf import settings

from .words import all_known_words

logger = logging.getLogger(__name__)


@dataclass
class LookupResult:
    valid: bool
    definition: str | None = None
    source: str = "api"  # "api", "cache", "local", or "fail-open"


class DictionaryUnavailable(Exception):
    pass


def fetch_entry(word: str):
    """Call the API. Returns the parsed JSON list, None for 404, or raises."""
    url = settings.DICTIONARY_API_URL + word.lower()
    try:
        response = requests.get(url, timeout=settings.DICTIONARY_TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        raise DictionaryUnavailable(str(exc)) from exc
    if response.status_code == 404:
        return None
    if response.status_code != 200:
        raise DictionaryUnavailable(f"HTTP {response.status_code}")
    try:
        return response.json()
    except ValueError as exc:
        raise DictionaryUnavailable("bad JSON") from exc


def first_definition(entries) -> str | None:
    try:
        for entry in entries:
            for meaning in entry.get("meanings", []):
                for item in meaning.get("definitions", []):
                    text = item.get("definition")
                    if text:
                        part = meaning.get("partOfSpeech")
                        return f"({part}) {text}" if part else text
    except (AttributeError, TypeError):
        return None
    return None


def lookup(word: str) -> LookupResult:
    from ..models import DictionaryEntry  # avoid import cycle at module load

    word = word.upper()
    cached = DictionaryEntry.objects.filter(word=word).first()
    if cached:
        return LookupResult(cached.valid, cached.definition or None, "cache")

    try:
        entries = fetch_entry(word)
    except DictionaryUnavailable as exc:
        logger.warning("Dictionary API unavailable for %s: %s", word, exc)
        if word in all_known_words():
            return LookupResult(True, None, "local")
        if settings.DICTIONARY_FAIL_OPEN:
            return LookupResult(True, None, "fail-open")
        raise

    valid = entries is not None
    definition = first_definition(entries) if valid else None
    DictionaryEntry.objects.create(word=word, valid=valid, definition=definition or "")
    return LookupResult(valid, definition, "api")


def is_valid_guess(word: str) -> bool:
    word = word.upper()
    if word in all_known_words():
        return True
    return lookup(word).valid


def definition_for(word: str) -> str | None:
    try:
        return lookup(word).definition
    except DictionaryUnavailable:
        return None
