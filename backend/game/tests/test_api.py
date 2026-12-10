from datetime import timedelta
from unittest import mock

from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from config.asgi import application
from game.models import Challenge, Game, Match, Profile
from game.services import gameplay

from .helpers import client_for, patch_dictionary


class AuthTests(TestCase):
    def test_requires_sign_in(self):
        self.assertEqual(APIClient().get("/api/me/").status_code, 401)

    def test_dev_sign_in_creates_profile(self):
        data = client_for("Chase").get("/api/me/").json()
        self.assertEqual(data["display_name"], "Chase")
        self.assertEqual(Profile.objects.count(), 1)

    def test_rename(self):
        client = client_for("Chase")
        data = client.patch("/api/me/", {"display_name": "C. Medy"}, format="json").json()
        self.assertEqual(data["display_name"], "C. Medy")

    def test_public_config_hides_firebase_until_configured(self):
        self.assertEqual(APIClient().get("/api/config/").json(), {"firebase": None})
        env = {"FIREBASE_WEB_API_KEY": "k", "FIREBASE_AUTH_DOMAIN": "d", "FIREBASE_PROJECT_ID": "p"}
        with mock.patch.dict("os.environ", env):
            data = APIClient().get("/api/config/").json()["firebase"]
        self.assertEqual(data["projectId"], "p")

    def test_categories_are_public(self):
        keys = [c["key"] for c in APIClient().get("/api/categories/").json()]
        self.assertIn("howard", keys)


class SolitaireTests(TestCase):
    def setUp(self):
        self.client = client_for("Chase")
        self.dict_patch = patch_dictionary()
        self.dict_patch.start()

    def tearDown(self):
        self.dict_patch.stop()

    def new_game(self, word="PLANET", category="general"):
        with mock.patch("game.views.random_word", return_value=word):
            res = self.client.post("/api/games/", {"category": category}, format="json")
        self.assertEqual(res.status_code, 201)
        return res.json()

    def test_new_game_hides_word(self):
        game = self.new_game()
        self.assertNotIn("word", game)
        self.assertEqual(game["word_length"], 6)

    def test_win_scores_and_reveals_word(self):
        game = self.new_game()
        self.client.post(f"/api/games/{game['id']}/guess/", {"word": "planes"}, format="json")
        data = self.client.post(
            f"/api/games/{game['id']}/guess/", {"word": "PLANET"}, format="json"
        ).json()
        self.assertEqual(data["status"], "won")
        self.assertEqual(data["word"], "PLANET")
        # 100 base + 15 per spare guess (4 left)
        self.assertEqual(data["score"], 160)
        self.assertIn("first_win", [b["code"] for b in data["new_badges"]])
        self.assertIn("sharpshooter", [b["code"] for b in data["new_badges"]])

    def test_rejects_non_words_and_wrong_length(self):
        game = self.new_game()
        res = self.client.post(f"/api/games/{game['id']}/guess/", {"word": "XQZPTW"}, format="json")
        self.assertEqual(res.json()["code"], "not_a_word")
        res = self.client.post(f"/api/games/{game['id']}/guess/", {"word": "CRANE"}, format="json")
        self.assertEqual(res.json()["code"], "wrong_length")
        res = self.client.post(f"/api/games/{game['id']}/guess/", {"word": "PLAN3T"}, format="json")
        self.assertEqual(res.status_code, 400)
        # Rejected guesses don't use up attempts.
        self.assertEqual(self.client.get(f"/api/games/{game['id']}/").json()["guesses"], [])

    def test_runs_out_of_guesses(self):
        game = self.new_game()
        for _ in range(6):
            data = self.client.post(
                f"/api/games/{game['id']}/guess/", {"word": "STREAM"}, format="json"
            ).json()
        self.assertEqual(data["status"], "lost")
        self.assertEqual(data["score"], 0)
        res = self.client.post(f"/api/games/{game['id']}/guess/", {"word": "PLANET"}, format="json")
        self.assertEqual(res.json()["code"], "game_over")

    def test_hints_cost_points(self):
        game = self.new_game()
        first = self.client.post(f"/api/games/{game['id']}/hint/").json()
        self.assertEqual(first["new_hint"]["kind"], "definition")
        second = self.client.post(f"/api/games/{game['id']}/hint/").json()
        self.assertEqual(second["new_hint"]["kind"], "letter")
        data = self.client.post(
            f"/api/games/{game['id']}/guess/", {"word": "PLANET"}, format="json"
        ).json()
        # 100 + 15*5 - 20*2
        self.assertEqual(data["score"], 135)
        self.assertNotIn("sharpshooter", [b["code"] for b in data.get("new_badges", [])])

    def test_hint_limit(self):
        game = self.new_game()
        for _ in range(gameplay.MAX_HINTS):
            self.client.post(f"/api/games/{game['id']}/hint/")
        res = self.client.post(f"/api/games/{game['id']}/hint/")
        self.assertEqual(res.json()["code"], "no_hints")

    def test_reveal_ends_with_penalty(self):
        game = self.new_game()
        data = self.client.post(f"/api/games/{game['id']}/reveal/").json()
        self.assertEqual(data["status"], "revealed")
        self.assertEqual(data["word"], "PLANET")
        self.assertEqual(data["score"], gameplay.REVEAL_PENALTY)

    def test_cannot_touch_someone_elses_game(self):
        game = self.new_game()
        other = client_for("Kwesi")
        self.assertEqual(other.get(f"/api/games/{game['id']}/").status_code, 404)


class DailyTests(TestCase):
    def setUp(self):
        self.dict_patch = patch_dictionary()
        self.dict_patch.start()

    def tearDown(self):
        self.dict_patch.stop()

    def test_same_puzzle_for_everyone_once_per_day(self):
        a = client_for("Chase").post("/api/games/", {"mode": "daily"}, format="json").json()
        again = client_for("Chase").post("/api/games/", {"mode": "daily"}, format="json").json()
        b = client_for("Grace").post("/api/games/", {"mode": "daily"}, format="json").json()
        self.assertEqual(a["id"], again["id"])
        self.assertEqual(Game.objects.get(pk=a["id"]).word, Game.objects.get(pk=b["id"]).word)

    def test_streak_and_summary(self):
        client = client_for("Chase")
        profile_user = client.get("/api/me/").json()
        profile = Profile.objects.get(user_id=profile_user["id"])
        profile.current_streak = 2
        profile.last_daily_win = timezone.localdate() - timedelta(days=1)
        profile.save()

        game = client.post("/api/games/", {"mode": "daily"}, format="json").json()
        word = Game.objects.get(pk=game["id"]).word
        data = client.post(f"/api/games/{game['id']}/guess/", {"word": word}, format="json").json()
        self.assertIn("streak_3", [b["code"] for b in data["new_badges"]])
        me = client.get("/api/me/").json()
        self.assertEqual(me["current_streak"], 3)

        summary = client.get("/api/daily/").json()
        self.assertEqual(summary["solved"], 1)
        self.assertEqual(summary["distribution"], [{"guesses": 1, "count": 1}])

    def test_loss_resets_streak(self):
        client = client_for("Chase")
        uid = client.get("/api/me/").json()["id"]
        Profile.objects.filter(user_id=uid).update(current_streak=5)
        game = client.post("/api/games/", {"mode": "daily"}, format="json").json()
        client.post(f"/api/games/{game['id']}/reveal/")
        self.assertEqual(client.get("/api/me/").json()["current_streak"], 0)


class ChallengeTests(TestCase):
    def setUp(self):
        self.creator = client_for("Jillian")
        self.player = client_for("Marquez")
        self.dict_patch = patch_dictionary()
        self.dict_patch.start()

    def tearDown(self):
        self.dict_patch.stop()

    def create(self, **overrides):
        body = {
            "title": "Yard Day",
            "word": "bison",
            "category": "howard",
            "clues": ["Our mascot", "  "],
            "max_attempts": 4,
        }
        body.update(overrides)
        return self.creator.post("/api/challenges/", body, format="json")

    def test_create_validates(self):
        self.assertEqual(self.create(word="ab").status_code, 400)
        self.assertEqual(self.create(word="bi5on").status_code, 400)
        self.assertEqual(self.create(category="nope").status_code, 400)
        res = self.create()
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["word"], "BISON")  # creator sees it
        self.assertEqual(data["clues"], ["Our mascot"])  # blank clue dropped
        self.assertEqual([b["code"] for b in data["new_badges"]], ["creator"])

    def test_list_hides_word_and_filters_by_category(self):
        self.create()
        self.create(title="Tunes", word="tempo", category="music")
        rows = self.player.get("/api/challenges/?category=howard").json()
        self.assertEqual(len(rows), 1)
        self.assertNotIn("word", rows[0])

    def test_play_uses_clues_attempt_limit_and_leaderboard(self):
        cid = self.create().json()["id"]
        self.assertEqual(
            self.creator.post(f"/api/challenges/{cid}/play/").json()["code"], "own_challenge"
        )
        game = self.player.post(f"/api/challenges/{cid}/play/").json()
        self.assertEqual(game["max_guesses"], 4)
        hint = self.player.post(f"/api/games/{game['id']}/hint/").json()["new_hint"]
        self.assertEqual(hint, {"kind": "clue", "text": "Our mascot"})
        done = self.player.post(
            f"/api/games/{game['id']}/guess/", {"word": "BISON"}, format="json"
        ).json()
        self.assertEqual(done["status"], "won")
        self.assertIn("challenger", [b["code"] for b in done["new_badges"]])

        # Playing again returns the same attempt, not a fresh one.
        again = self.player.post(f"/api/challenges/{cid}/play/").json()
        self.assertEqual(again["id"], game["id"])

        board = self.player.get(f"/api/challenges/{cid}/leaderboard/").json()
        self.assertEqual(board["attempts"][0]["display_name"], "Marquez")
        self.assertEqual(board["attempts"][0]["rank"], 1)
        self.assertEqual(board["challenge"]["solves"], 1)

    def test_only_creator_can_delete(self):
        cid = self.create().json()["id"]
        self.assertEqual(self.player.delete(f"/api/challenges/{cid}/").status_code, 403)
        self.assertEqual(self.creator.delete(f"/api/challenges/{cid}/").status_code, 204)
        self.assertFalse(Challenge.objects.exists())


class MatchTests(TestCase):
    def setUp(self):
        self.host = client_for("Kwesi")
        self.guest = client_for("Grace")
        self.dict_patch = patch_dictionary()
        self.dict_patch.start()

    def tearDown(self):
        self.dict_patch.stop()

    def test_full_race(self):
        with mock.patch("game.services.matches.random_word", return_value="PLANT"):
            room = self.host.post("/api/matches/", {"category": "general"}, format="json").json()
        code = room["code"]
        self.assertEqual(room["status"], "waiting")
        self.assertNotIn("word", room)

        joined = self.guest.post(f"/api/matches/{code.lower()}/join/").json()
        self.assertEqual(len(joined["players"]), 2)

        # Guests can't start; guesses before the start are refused.
        self.assertEqual(self.guest.post(f"/api/matches/{code}/start/").json()["code"], "not_host")
        early = self.guest.post(
            f"/api/games/{joined['my_game']['id']}/guess/", {"word": "PLANT"}, format="json"
        )
        self.assertEqual(early.json()["code"], "not_started")

        started = self.host.post(f"/api/matches/{code}/start/").json()
        self.assertEqual(started["status"], "playing")
        self.assertEqual(self.guest.post(f"/api/matches/{code}/join/").status_code, 200)  # rejoin ok
        late = client_for("Latecomer").post(f"/api/matches/{code}/join/")
        self.assertEqual(late.json()["code"], "already_started")

        host_game = started["my_game"]["id"]
        guest_game = joined["my_game"]["id"]
        self.assertEqual(
            self.host.post(f"/api/games/{host_game}/hint/").json()["code"], "no_hints"
        )

        self.guest.post(f"/api/games/{guest_game}/guess/", {"word": "TRAIN"}, format="json")
        self.guest.post(f"/api/games/{guest_game}/guess/", {"word": "PLANT"}, format="json")
        last = self.host.post(f"/api/games/{host_game}/guess/", {"word": "PLANT"}, format="json")
        self.assertEqual(last.json()["status"], "won")

        final = self.host.get(f"/api/matches/{code}/").json()
        self.assertEqual(final["status"], "finished")
        self.assertEqual(final["word"], "PLANT")
        first, second = final["players"]
        self.assertEqual(first["display_name"], "Kwesi")  # 1 guess beats 2
        self.assertEqual(first["score"], 175 + 50)
        self.assertEqual(second["score"], 160 + 30)
        # Race winner badge belongs to the host, who also made the last move.
        self.assertIn("race_winner", [b["code"] for b in last.json()["new_badges"]])

    def test_guest_last_move_does_not_get_hosts_badge(self):
        with mock.patch("game.services.matches.random_word", return_value="PLANT"):
            code = self.host.post("/api/matches/", {}, format="json").json()["code"]
        guest = self.guest.post(f"/api/matches/{code}/join/").json()["my_game"]["id"]
        host = self.host.post(f"/api/matches/{code}/start/").json()["my_game"]["id"]
        self.host.post(f"/api/games/{host}/guess/", {"word": "PLANT"}, format="json")
        res = self.guest.post(f"/api/games/{guest}/guess/", {"word": "PLANT"}, format="json")
        self.assertNotIn("race_winner", [b["code"] for b in res.json().get("new_badges", [])])
        self.assertTrue(Match.objects.get(code=code).status == Match.FINISHED)


class LeaderboardTests(TestCase):
    def setUp(self):
        self.dict_patch = patch_dictionary()
        self.dict_patch.start()

    def tearDown(self):
        self.dict_patch.stop()

    def win_solitaire(self, client, guesses=("PLANET",)):
        with mock.patch("game.views.random_word", return_value="PLANET"):
            gid = client.post("/api/games/", {}, format="json").json()["id"]
        for word in guesses:
            client.post(f"/api/games/{gid}/guess/", {"word": word}, format="json")

    def test_ranks_by_points_and_marks_me(self):
        chase, grace = client_for("Chase"), client_for("Grace")
        self.win_solitaire(chase, ["PLANES", "PLANET"])
        self.win_solitaire(grace)
        board = chase.get("/api/leaderboard/").json()
        self.assertEqual([r["display_name"] for r in board["rows"]], ["Grace", "Chase"])
        self.assertEqual(board["me"]["rank"], 2)
        self.assertTrue(board["rows"][1]["is_me"])
        self.assertEqual(APIClient().get("/api/leaderboard/?mode=challenge").json()["rows"], [])
        self.assertEqual(APIClient().get("/api/leaderboard/?mode=bogus").status_code, 400)


class WebsocketTests(TransactionTestCase):
    def test_socket_receives_live_state(self):
        host, guest = client_for("Kwesi"), client_for("Grace")
        with mock.patch("game.services.matches.random_word", return_value="PLANT"):
            code = host.post("/api/matches/", {}, format="json").json()["code"]

        async def scenario():
            from channels.db import database_sync_to_async

            outsider = WebsocketCommunicator(application, f"/ws/matches/{code}/?token=Dev%20Nobody")
            connected, close_code = await outsider.connect()
            self.assertFalse(connected)

            comm = WebsocketCommunicator(application, f"/ws/matches/{code}/?token=Dev%20Kwesi")
            connected, _ = await comm.connect()
            self.assertTrue(connected)
            first = await comm.receive_json_from()
            self.assertEqual(len(first["state"]["players"]), 1)

            await database_sync_to_async(guest.post)(f"/api/matches/{code}/join/")
            update = await comm.receive_json_from(timeout=3)
            self.assertEqual(len(update["state"]["players"]), 2)
            await comm.disconnect()

        async_to_sync(scenario)()
