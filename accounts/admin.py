from django.contrib import admin

from .models import Invite


@admin.register(Invite)
class InviteAdmin(admin.ModelAdmin):
    list_display = ("__str__", "status", "make_admin", "created_at", "expires_at", "used_by")
    list_filter = ("make_admin", "revoked")
    readonly_fields = ("token", "created_at", "used_by", "used_at")
