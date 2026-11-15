from django.contrib import admin

from .models import CoolingCenter


@admin.register(CoolingCenter)
class CoolingCenterAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "manager",
        "organization",
        "address",
        "approval_status",
        "status",
        "current_occupancy",
        "capacity",
        "is_archived",
    )
    list_filter = ("approval_status", "status", "is_archived", "organization")
    search_fields = ("name", "address", "manager__username")
