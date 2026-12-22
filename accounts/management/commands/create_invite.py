from django.core.management.base import BaseCommand

from accounts.models import Invite


class Command(BaseCommand):
    help = "Create an invite link from the command line (used to bootstrap the first admin)."

    def add_arguments(self, parser):
        parser.add_argument("--admin", action="store_true", help="The new account becomes an admin.")
        parser.add_argument("--note", default="", help="Who the invite is for.")
        parser.add_argument(
            "--base-url", default="http://localhost:8000", help="Site address to put in front of the link."
        )

    def handle(self, *args, **opts):
        invite = Invite.objects.create(note=opts["note"], make_admin=opts["admin"])
        url = opts["base_url"].rstrip("/") + invite.get_absolute_url()
        kind = "admin invite" if invite.make_admin else "invite"
        self.stdout.write(f"New {kind}, valid until {invite.expires_at:%Y-%m-%d %H:%M}:\n{url}")
