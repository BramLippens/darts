from datetime import timedelta
from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Invite

SIGNUP = {"username": "sam", "first_name": "Sam", "password1": "tr1ple-twenty!", "password2": "tr1ple-twenty!"}


class InviteFlowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("bram", password="x", is_staff=True, is_superuser=True)

    def test_accepting_invite_creates_member_and_logs_in(self):
        invite = Invite.objects.create(note="Sam", created_by=self.admin)
        r = self.client.post(invite.get_absolute_url(), SIGNUP)
        self.assertRedirects(r, reverse("home"))
        sam = User.objects.get(username="sam")
        self.assertEqual(sam.first_name, "Sam")
        self.assertFalse(sam.is_staff)
        invite.refresh_from_db()
        self.assertEqual(invite.used_by, sam)
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)

    def test_invite_works_only_once(self):
        invite = Invite.objects.create()
        self.client.post(invite.get_absolute_url(), SIGNUP)
        self.client.logout()
        r = self.client.post(invite.get_absolute_url(), {**SIGNUP, "username": "sam2"})
        self.assertEqual(r.status_code, 410)
        self.assertFalse(User.objects.filter(username="sam2").exists())

    def test_expired_and_revoked_invites_are_refused(self):
        expired = Invite.objects.create(expires_at=timezone.now() - timedelta(minutes=1))
        revoked = Invite.objects.create(revoked=True)
        for invite in (expired, revoked):
            self.assertEqual(self.client.get(invite.get_absolute_url()).status_code, 410)

    def test_unknown_token_is_404(self):
        self.assertEqual(self.client.get("/invite/nope/").status_code, 404)

    def test_admin_invite_makes_admin(self):
        invite = Invite.objects.create(make_admin=True)
        self.client.post(invite.get_absolute_url(), SIGNUP)
        sam = User.objects.get(username="sam")
        self.assertTrue(sam.is_staff and sam.is_superuser)

    def test_only_staff_can_manage_invites(self):
        User.objects.create_user("joe", password="x")
        self.client.login(username="joe", password="x")
        self.client.post(reverse("invites"), {"note": "sneaky"})
        self.assertFalse(Invite.objects.exists())
        self.client.login(username="bram", password="x")
        self.client.post(reverse("invites"), {"note": "Sam"})
        self.assertEqual(Invite.objects.get().created_by, self.admin)

    def test_revoke(self):
        invite = Invite.objects.create()
        self.client.login(username="bram", password="x")
        self.client.post(reverse("revoke_invite", args=[invite.pk]))
        invite.refresh_from_db()
        self.assertEqual(invite.status, "revoked")

    def test_pages_require_login(self):
        for name in ("home", "history", "leaderboard"):
            r = self.client.get(reverse(name))
            self.assertRedirects(r, f"{reverse('login')}?next={reverse(name)}")

    def test_create_invite_command(self):
        out = StringIO()
        call_command("create_invite", "--admin", "--base-url", "https://darts.example", stdout=out)
        invite = Invite.objects.get()
        self.assertTrue(invite.make_admin)
        self.assertIn(f"https://darts.example/invite/{invite.token}/", out.getvalue())
