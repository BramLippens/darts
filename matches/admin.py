from django.contrib import admin

from .models import Match, MatchPlayer


class MatchPlayerInline(admin.TabularInline):
    model = MatchPlayer
    extra = 0


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ("__str__", "played_at", "score_line", "recorded_by")
    list_filter = ("start_score", "double_out")
    readonly_fields = ("client_id", "played_at")
    inlines = [MatchPlayerInline]
