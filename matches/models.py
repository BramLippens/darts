import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse


class Match(models.Model):
    """A finished x01 match."""

    client_id = models.UUIDField(
        default=uuid.uuid4, unique=True, editable=False, help_text="Sent by the scorer so a retried save is not stored twice."
    )
    played_at = models.DateTimeField(auto_now_add=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="matches_recorded"
    )
    start_score = models.PositiveSmallIntegerField(default=501)
    double_out = models.BooleanField(default=True)
    legs_to_win = models.PositiveSmallIntegerField(default=3)

    class Meta:
        ordering = ["-played_at"]
        verbose_name_plural = "matches"

    def __str__(self):
        names = " vs ".join(p.display_name for p in self.players.all())
        return f"{self.start_score}: {names} ({self.played_at:%Y-%m-%d})"

    def get_absolute_url(self):
        return reverse("match_detail", args=[self.pk])

    @property
    def winner(self):
        return next((p for p in self.players.all() if p.is_winner), None)

    @property
    def score_line(self):
        return "–".join(str(p.legs_won) for p in self.players.all())


class MatchPlayer(models.Model):
    """One player's result in a match: a member account or a named guest."""

    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name="players")
    position = models.PositiveSmallIntegerField(help_text="Throwing order, starting at 0.")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="match_results"
    )
    guest_name = models.CharField(max_length=30, blank=True)
    is_winner = models.BooleanField(default=False)
    legs_won = models.PositiveSmallIntegerField(default=0)
    darts_thrown = models.PositiveIntegerField(default=0)
    points_scored = models.PositiveIntegerField(default=0)
    highest_visit = models.PositiveSmallIntegerField(default=0)
    best_checkout = models.PositiveSmallIntegerField(default=0)
    tons = models.PositiveSmallIntegerField(default=0, help_text="Visits of 100–179.")
    one_eighties = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["match", "position"]
        constraints = [
            models.UniqueConstraint(fields=["match", "position"], name="unique_position_per_match"),
            models.CheckConstraint(
                condition=models.Q(user__isnull=False) | ~models.Q(guest_name=""),
                name="player_is_member_or_named_guest",
            ),
        ]

    def __str__(self):
        return self.display_name

    @property
    def is_guest(self):
        return self.user_id is None

    @property
    def display_name(self):
        if self.user_id:
            return display_name(self.user)
        return self.guest_name or "Guest"

    @property
    def average(self):
        """Three-dart average."""
        return round(self.points_scored / self.darts_thrown * 3, 1) if self.darts_thrown else None


def display_name(user):
    return user.get_full_name() or user.username
