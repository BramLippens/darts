import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


def new_token():
    return secrets.token_urlsafe(24)


def default_expiry():
    return timezone.now() + timedelta(days=settings.INVITE_VALID_DAYS)


class Invite(models.Model):
    """A single-use link that lets someone create an account."""

    token = models.CharField(max_length=64, unique=True, default=new_token, editable=False)
    note = models.CharField(
        max_length=100, blank=True, help_text="Who this invite is for, e.g. their name. Only you see it."
    )
    make_admin = models.BooleanField(default=False, help_text="The new account becomes an admin.")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="invites_sent"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(default=default_expiry)
    used_by = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="invite_used"
    )
    used_at = models.DateTimeField(null=True, blank=True)
    revoked = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.note or f"Invite {self.pk}"

    @property
    def status(self):
        if self.used_at:
            return "used"
        if self.revoked:
            return "revoked"
        if self.expires_at <= timezone.now():
            return "expired"
        return "open"

    @property
    def is_usable(self):
        return self.status == "open"

    def get_absolute_url(self):
        return reverse("accept_invite", args=[self.token])
