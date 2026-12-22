from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import AcceptInviteForm, InviteForm
from .models import Invite


def accept_invite(request, token):
    invite = get_object_or_404(Invite, token=token)
    if request.user.is_authenticated:
        messages.info(request, "You're already logged in.")
        return redirect("home")
    if not invite.is_usable:
        return render(request, "accounts/invite_invalid.html", {"invite": invite}, status=410)

    form = AcceptInviteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            # Lock the row so two simultaneous submits can't both use one invite.
            invite = Invite.objects.select_for_update().get(pk=invite.pk)
            if not invite.is_usable:
                return render(request, "accounts/invite_invalid.html", {"invite": invite}, status=410)
            user = form.save(commit=False)
            user.is_staff = user.is_superuser = invite.make_admin
            user.save()
            invite.used_by, invite.used_at = user, timezone.now()
            invite.save(update_fields=["used_by", "used_at"])
        login(request, user)
        messages.success(request, f"Welcome, {user.first_name}! Your account is ready.")
        return redirect("home")
    return render(request, "accounts/accept_invite.html", {"form": form, "invite": invite})


@staff_member_required
def invites(request):
    form = InviteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        invite = form.save(commit=False)
        invite.created_by = request.user
        invite.save()
        messages.success(request, "Invite created. Copy the link below and send it to them.")
        return redirect("invites")
    all_invites = Invite.objects.select_related("used_by", "created_by")
    links = {i.pk: request.build_absolute_uri(i.get_absolute_url()) for i in all_invites}
    rows = [(i, links[i.pk]) for i in all_invites]
    return render(request, "accounts/invites.html", {"form": form, "rows": rows})


@staff_member_required
@require_POST
def revoke_invite(request, pk):
    invite = get_object_or_404(Invite, pk=pk)
    if invite.is_usable:
        invite.revoked = True
        invite.save(update_fields=["revoked"])
        messages.success(request, "Invite revoked; the link no longer works.")
    return redirect("invites")
