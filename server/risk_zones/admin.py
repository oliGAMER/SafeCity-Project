from django.contrib import admin

from .models import RiskZone


@admin.register(RiskZone)
class RiskZoneAdmin(admin.ModelAdmin):
    list_display = ("name", "radius_meters", "current_severity", "latest_heat_index", "is_archived")
    list_filter = ("current_severity", "is_archived")
    search_fields = ("name",)

    def has_delete_permission(self, request, obj=None):
        # Zones are archived, never deleted (US-3.1), so their history stays.
        # To remove one, tick "Is archived" and save.
        return False
