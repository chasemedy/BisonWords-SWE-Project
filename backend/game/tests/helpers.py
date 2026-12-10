from unittest import mock

from rest_framework.test import APIClient

FAKE_DICTIONARY = {
    "CRANE": [{"meanings": [{"partOfSpeech": "noun", "definitions": [{"definition": "A tall bird."}]}]}],
    "SLATE": [{"meanings": []}],
    "PLANT": [{"meanings": []}],
    "TRAIN": [{"meanings": []}],
    "BLAST": [{"meanings": []}],
    "PLANET": [
        {"meanings": [{"partOfSpeech": "noun", "definitions": [{"definition": "A body orbiting a star."}]}]}
    ],
    "PLANES": [{"meanings": []}],
    "STREAM": [{"meanings": []}],
}


def fake_fetch(word):
    return FAKE_DICTIONARY.get(word.upper())


def patch_dictionary():
    return mock.patch("game.services.dictionary.fetch_entry", side_effect=fake_fetch)


def client_for(name):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Dev {name}")
    return client
