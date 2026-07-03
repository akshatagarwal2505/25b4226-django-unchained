from django.contrib import admin

from .models import Bounty


@admin.register(Bounty)
class BountyAdmin(admin.ModelAdmin):
    list_display = ("id", "target_name", "reward", "status", "owner", "created_at")
    list_filter = ("status",)
    search_fields = ("target_name", "owner__username")
