from unittest import mock

from django.test import TestCase, override_settings

from game.models import DictionaryEntry
from game.services import dictionary
from game.services.dictionary import DictionaryUnavailable

from .helpers import patch_dictionary


class DictionaryTests(TestCase):
    def test_known_bank_word_skips_api(self):
        with mock.patch("game.services.dictionary.fetch_entry") as fetch:
            self.assertTrue(dictionary.is_valid_guess("BISON"))
            fetch.assert_not_called()

    def test_valid_word_from_api_is_cached(self):
        with patch_dictionary() as fetch:
            self.assertTrue(dictionary.is_valid_guess("CRANE"))
            self.assertTrue(dictionary.is_valid_guess("crane"))
            self.assertEqual(fetch.call_count, 1)
        self.assertTrue(DictionaryEntry.objects.get(word="CRANE").valid)

    def test_unknown_word_rejected_and_cached(self):
        with patch_dictionary() as fetch:
            self.assertFalse(dictionary.is_valid_guess("XQZPT"))
            self.assertFalse(dictionary.is_valid_guess("XQZPT"))
            self.assertEqual(fetch.call_count, 1)

    def test_definition_parsed(self):
        with patch_dictionary():
            self.assertEqual(dictionary.definition_for("CRANE"), "(noun) A tall bird.")

    @override_settings(DICTIONARY_FAIL_OPEN=True)
    def test_outage_fails_open(self):
        with mock.patch(
            "game.services.dictionary.fetch_entry", side_effect=DictionaryUnavailable("down")
        ):
            self.assertTrue(dictionary.is_valid_guess("WHATEVER"))
        # An outage must not poison the cache.
        self.assertFalse(DictionaryEntry.objects.filter(word="WHATEVER").exists())

    @override_settings(DICTIONARY_FAIL_OPEN=False)
    def test_outage_fails_closed_when_configured(self):
        with mock.patch(
            "game.services.dictionary.fetch_entry", side_effect=DictionaryUnavailable("down")
        ):
            with self.assertRaises(DictionaryUnavailable):
                dictionary.is_valid_guess("WHATEVER")

    def test_fetch_entry_maps_http_codes(self):
        response = mock.Mock(status_code=404)
        with mock.patch("game.services.dictionary.requests.get", return_value=response):
            self.assertIsNone(dictionary.fetch_entry("nope"))
        response = mock.Mock(status_code=500)
        with mock.patch("game.services.dictionary.requests.get", return_value=response):
            with self.assertRaises(DictionaryUnavailable):
                dictionary.fetch_entry("boom")
