import json

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Max, Prefetch, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from .models import Match, MatchPlayer, display_name
from .validation import MatchError, parse_match


def _matches_with_players():
    return Match.objects.prefetch_related(
        Prefetch("players", queryset=MatchPlayer.objects.select_related("user"))
    )


@login_required
@ensure_csrf_cookie
def scorer(request):
    members = [
        {"id": u.pk, "name": display_name(u)}
        for u in User.objects.filter(is_active=True).order_by("first_name", "username")
    ]
    me = {"id": request.user.pk, "name": display_name(request.user)}
    return render(request, "matches/scorer.html", {"members": members, "me": me})


@require_POST
def save_match(request):
    # Answer with JSON rather than a login redirect, so the scorer can show a clear message.
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Your session expired. Log in again in another tab, then retry."}, status=401)
    try:
        data = json.loads(request.body)
        fields, rows = parse_match(data)
    except json.JSONDecodeError:
        return JsonResponse({"error": "The request was not valid JSON"}, status=400)
    except MatchError as e:
        return JsonResponse({"error": str(e)}, status=400)

    existing = Match.objects.filter(client_id=fields["client_id"]).first()
    if existing:
        # The scorer retried a save that already went through.
        return JsonResponse({"id": existing.pk, "url": existing.get_absolute_url()})
    try:
        with transaction.atomic():
            match = Match.objects.create(recorded_by=request.user, **fields)
            MatchPlayer.objects.bulk_create(MatchPlayer(match=match, **row) for row in rows)
    except IntegrityError:
        match = Match.objects.get(client_id=fields["client_id"])
    return JsonResponse({"id": match.pk, "url": match.get_absolute_url()}, status=201)


@login_required
def history(request):
    page = Paginator(_matches_with_players(), 25).get_page(request.GET.get("page"))
    return render(request, "matches/history.html", {"page": page})


@login_required
def match_detail(request, pk):
    match = get_object_or_404(_matches_with_players().select_related("recorded_by"), pk=pk)
    return render(request, "matches/match_detail.html", {"match": match})


def _member_stats(users):
    """Annotate users with their totals across all recorded matches."""
    return users.annotate(
        played=Count("match_results"),
        won=Count("match_results", filter=Q(match_results__is_winner=True)),
        darts=Sum("match_results__darts_thrown"),
        points=Sum("match_results__points_scored"),
        legs=Sum("match_results__legs_won"),
        hi=Max("match_results__highest_visit"),
        checkout=Max("match_results__best_checkout"),
        t180=Sum("match_results__one_eighties"),
        tons=Sum("match_results__tons"),
    )


def _finish(u):
    u.display = display_name(u)
    u.average = round(u.points / u.darts * 3, 1) if u.darts else None
    u.win_rate = round(u.won / u.played * 100) if u.played else 0
    return u


@login_required
def leaderboard(request):
    rows = [_finish(u) for u in _member_stats(User.objects.filter(is_active=True)) if u.played]
    rows.sort(key=lambda u: (u.win_rate, u.average or 0, u.played), reverse=True)
    return render(request, "matches/leaderboard.html", {"rows": rows})


@login_required
def player(request, username):
    user = get_object_or_404(_member_stats(User.objects.all()), username=username)
    _finish(user)
    recent = _matches_with_players().filter(players__user=user).distinct()[:20]
    me = request.user
    h2h = None
    if me != user:
        shared = Match.objects.filter(players__user=me).filter(players__user=user)
        h2h = {
            "played": shared.count(),
            "mine": shared.filter(players__user=me, players__is_winner=True).count(),
            "theirs": shared.filter(players__user=user, players__is_winner=True).count(),
        }
    return render(request, "matches/player.html", {"player": user, "recent": recent, "h2h": h2h})
