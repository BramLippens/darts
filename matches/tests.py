import json
import uuid

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Match


def player(**kw):
    base = {"legs_won": 0, "darts_thrown": 30, "points_scored": 400, "highest_visit": 100,
            "best_checkout": 0, "tons": 1, "one_eighties": 0}
    return {**base, **kw}


class SaveMatchTests(TestCase):
    def setUp(self):
        self.bram = User.objects.create_user("bram", first_name="Bram", password="x")
        self.sam = User.objects.create_user("sam", first_name="Sam", password="x")
        self.client.login(username="bram", password="x")

    def payload(self, **kw):
        data = {
            "client_id": str(uuid.uuid4()), "start_score": 501, "double_out": True, "legs_to_win": 1,
            "players": [
                player(user_id=self.bram.pk, legs_won=1, darts_thrown=18, points_scored=501, highest_visit=140, best_checkout=81),
                player(guest_name="Visitor"),
            ],
        }
        data.update(kw)
        return data

    def post(self, data):
        return self.client.post(reverse("save_match"), json.dumps(data), content_type="application/json")

    def test_saves_member_and_guest(self):
        r = self.post(self.payload())
        self.assertEqual(r.status_code, 201)
        match = Match.objects.get()
        self.assertEqual(match.recorded_by, self.bram)
        winner, guest = match.players.all()
        self.assertTrue(winner.is_winner)
        self.assertEqual(winner.user, self.bram)
        self.assertEqual(winner.average, 83.5)
        self.assertEqual(guest.display_name, "Visitor")
        self.assertTrue(guest.is_guest)
        self.assertEqual(r.json()["url"], match.get_absolute_url())

    def test_retry_with_same_client_id_does_not_duplicate(self):
        data = self.payload()
        self.assertEqual(self.post(data).status_code, 201)
        r = self.post(data)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Match.objects.count(), 1)

    def test_requires_login(self):
        self.client.logout()
        r = self.post(self.payload())
        self.assertEqual(r.status_code, 401)
        self.assertFalse(Match.objects.exists())

    def test_requires_csrf_token(self):
        from django.test import Client
        c = Client(enforce_csrf_checks=True)
        c.login(username="bram", password="x")
        r = c.post(reverse("save_match"), json.dumps(self.payload()), content_type="application/json")
        self.assertEqual(r.status_code, 403)

    def assertRejected(self, data, fragment):
        r = self.post(data)
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn(fragment, r.json()["error"])
        self.assertFalse(Match.objects.exists())

    def test_rejects_bad_matches(self):
        p = self.payload()["players"]
        cases = [
            (self.payload(start_score=999), "start_score"),
            (self.payload(players=[]), "1 to 4 players"),
            (self.payload(players=[p[0], player(legs_won=1, guest_name="X", points_scored=501)]), "Exactly one"),
            (self.payload(players=[{**p[0], "legs_won": 0, "best_checkout": 0}, p[1]]), "Exactly one"),
            (self.payload(players=[p[0], player()]), "member or a guest"),
            (self.payload(players=[p[0], player(user_id=99999)]), "not a known member"),
            (self.payload(players=[p[0], player(user_id=self.bram.pk)]), "twice"),
            (self.payload(players=[{**p[0], "points_scored": 5000}, p[1]]), "darts allow"),
            (self.payload(players=[{**p[0], "highest_visit": 200}, p[1]]), "above 180"),
            (self.payload(players=[{**p[0], "best_checkout": 175}, p[1]]), "not possible"),
            (self.payload(players=[{**p[0], "darts_thrown": -1}, p[1]]), "0 or more"),
            (self.payload(players=[{**p[0], "one_eighties": 3}, p[1]]), "100+"),
            (self.payload(client_id="nope"), "UUID"),
        ]
        for data, fragment in cases:
            with self.subTest(fragment=fragment):
                self.assertRejected(data, fragment)

    def test_inactive_member_rejected(self):
        self.sam.is_active = False
        self.sam.save()
        p = self.payload()["players"]
        self.assertRejected(self.payload(players=[p[0], player(user_id=self.sam.pk)]), "not a known member")


class StatsPageTests(TestCase):
    def setUp(self):
        self.bram = User.objects.create_user("bram", first_name="Bram", password="x")
        self.sam = User.objects.create_user("sam", first_name="Sam", password="x")
        self.client.login(username="bram", password="x")
        for winner, loser in [(self.bram, self.sam), (self.bram, self.sam), (self.sam, self.bram)]:
            self.client.post(reverse("save_match"), json.dumps({
                "client_id": str(uuid.uuid4()), "start_score": 301, "double_out": True, "legs_to_win": 1,
                "players": [
                    player(user_id=winner.pk, legs_won=1, darts_thrown=12, points_scored=301, best_checkout=40),
                    player(user_id=loser.pk, darts_thrown=12, points_scored=200),
                ],
            }), content_type="application/json")

    def test_leaderboard_ranks_by_win_rate(self):
        r = self.client.get(reverse("leaderboard"))
        rows = r.context["rows"]
        self.assertEqual([u.username for u in rows], ["bram", "sam"])
        self.assertEqual((rows[0].played, rows[0].won, rows[0].win_rate), (3, 2, 67))
        self.assertEqual(rows[0].average, round((301 * 2 + 200) / 36 * 3, 1))

    def test_player_page_and_head_to_head(self):
        r = self.client.get(reverse("player", args=["sam"]))
        self.assertEqual(r.context["h2h"], {"played": 3, "mine": 2, "theirs": 1})
        self.assertContains(r, "Recent matches")

    def test_history_and_detail(self):
        r = self.client.get(reverse("history"))
        self.assertEqual(len(r.context["page"].object_list), 3)
        match = Match.objects.first()
        self.assertContains(self.client.get(match.get_absolute_url()), "won 1–0")

    def test_scorer_lists_members(self):
        r = self.client.get(reverse("home"))
        self.assertContains(r, 'id="members-data"')
        self.assertEqual(r.context["me"], {"id": self.bram.pk, "name": "Bram"})
