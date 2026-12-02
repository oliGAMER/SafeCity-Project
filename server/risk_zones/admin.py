from django.contrib import admin
from django.db import transaction

from .models import CheckIn, RiskZone, SeverityChange
from .severity import record_change


@admin.register(RiskZone)
class RiskZoneAdmin(admin.ModelAdmin):
    list_display = ("name", "radius_meters", "current_severity", "latest_heat_index", "is_archived")
    list_filter = ("current_severity", "is_archived")
    search_fields = ("name",)

    def save_model(self, request, obj, form, change):
        """Log a severity set by hand here, so history and check-in prompts see it like any other change."""
        previous = "none"  # a zone made in admin starts from the default level
        if change:
            previous = RiskZone.objects.filter(pk=obj.pk).values_list("current_severity", flat=True).first() or "none"
        with transaction.atomic():
            super().save_model(request, obj, form, change)
            if obj.current_severity != previous:
                record_change(obj, previous, obj.current_severity)

    def has_delete_permission(self, request, obj=None):
        # Zones are archived, never deleted (US-3.1), so their history stays.
        # To remove one, tick "Is archived" and save.
        return False


@admin.register(SeverityChange)
class SeverityChangeAdmin(admin.ModelAdmin):
    """Read-only history of severity changes (US-3.3)."""

    list_display = ("zone", "old_severity", "new_severity", "heat_index", "changed_at")
    list_filter = ("new_severity",)
    search_fields = ("zone__name",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CheckIn)
class CheckInAdmin(admin.ModelAdmin):
    """Read-only log of heat check-ins and the answers to them (US-3.4)."""

    list_display = ("zone", "user", "severity", "response", "prompted_at", "responded_at")
    list_filter = ("severity", "response")
    search_fields = ("zone__name", "user__username")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
