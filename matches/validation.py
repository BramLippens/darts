"""Checks a finished match sent by the scorer before it is stored."""

import uuid

from django.contrib.auth.models import User

START_SCORES = {301, 501, 701}
MAX_PLAYERS = 4
MAX_LEGS = 13
STAT_FIELDS = ("legs_won", "darts_thrown", "points_scored", "highest_visit", "best_checkout", "tons", "one_eighties")


class MatchError(ValueError):
    pass


def _int(value, field):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise MatchError(f"{field} must be a whole number of 0 or more")
    return value


def parse_match(data):
    """Return (match_fields, player_rows) or raise MatchError."""
    if not isinstance(data, dict):
        raise MatchError("Expected a JSON object")

    try:
        client_id = uuid.UUID(str(data.get("client_id")))
    except ValueError:
        raise MatchError("client_id must be a UUID") from None

    start = data.get("start_score")
    if start not in START_SCORES:
        raise MatchError("start_score must be 301, 501 or 701")
    legs_to_win = data.get("legs_to_win")
    if isinstance(legs_to_win, bool) or not isinstance(legs_to_win, int) or not 1 <= legs_to_win <= MAX_LEGS:
        raise MatchError(f"legs_to_win must be between 1 and {MAX_LEGS}")
    double_out = data.get("double_out")
    if not isinstance(double_out, bool):
        raise MatchError("double_out must be true or false")

    players = data.get("players")
    if not isinstance(players, list) or not 1 <= len(players) <= MAX_PLAYERS:
        raise MatchError(f"A match needs 1 to {MAX_PLAYERS} players")

    user_ids = [p.get("user_id") for p in players if isinstance(p, dict) and p.get("user_id") is not None]
    users = User.objects.in_bulk([u for u in user_ids if isinstance(u, int) and not isinstance(u, bool)])
    seen_users = set()
    rows = []
    max_checkout = 170 if double_out else 180

    for i, p in enumerate(players):
        if not isinstance(p, dict):
            raise MatchError("Each player must be an object")
        label = f"Player {i + 1}"
        row = {"position": i, "user": None, "guest_name": ""}

        uid, guest = p.get("user_id"), p.get("guest_name")
        if uid is not None:
            user = users.get(uid) if isinstance(uid, int) and not isinstance(uid, bool) else None
            if user is None or not user.is_active:
                raise MatchError(f"{label} is not a known member")
            if uid in seen_users:
                raise MatchError(f"{label} appears twice in the match")
            seen_users.add(uid)
            row["user"] = user
        elif isinstance(guest, str) and guest.strip():
            name = guest.strip()
            if len(name) > 30:
                raise MatchError(f"{label}: guest names can be at most 30 characters")
            row["guest_name"] = name
        else:
            raise MatchError(f"{label} needs a member or a guest name")

        for field in STAT_FIELDS:
            row[field] = _int(p.get(field, 0), f"{label} {field}")

        if row["legs_won"] > legs_to_win:
            raise MatchError(f"{label} won more legs than the match needs")
        if row["points_scored"] > row["darts_thrown"] * 60:
            raise MatchError(f"{label} scored more points than their darts allow")
        if row["points_scored"] < row["legs_won"] * start:
            raise MatchError(f"{label} won legs without scoring enough points")
        if row["highest_visit"] > 180:
            raise MatchError(f"{label} highest visit is above 180")
        if row["best_checkout"] > max_checkout:
            raise MatchError(f"{label} checkout is not possible")
        if row["best_checkout"] and not row["legs_won"]:
            raise MatchError(f"{label} has a checkout but won no legs")
        if row["one_eighties"] * 180 + row["tons"] * 100 > row["points_scored"]:
            raise MatchError(f"{label} has more 100+ visits than their points allow")
        rows.append(row)

    winners = [r for r in rows if r["legs_won"] == legs_to_win]
    if len(winners) != 1:
        raise MatchError("Exactly one player must have won the match")
    winners[0]["is_winner"] = True

    match = {"client_id": client_id, "start_score": start, "double_out": double_out, "legs_to_win": legs_to_win}
    return match, rows
