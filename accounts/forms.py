from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Invite


class AcceptInviteForm(UserCreationForm):
    first_name = forms.CharField(
        label="Display name", max_length=30, help_text="Shown on the scoreboard and leaderboard, e.g. your first name."
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name")

    def clean_first_name(self):
        return self.cleaned_data["first_name"].strip()


class InviteForm(forms.ModelForm):
    class Meta:
        model = Invite
        fields = ("note", "make_admin")
        labels = {"note": "Who is it for?", "make_admin": "Make them an admin too"}
