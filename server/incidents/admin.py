from django.contrib import admin

from .models import DispatchPing, IncidentReport


class DispatchPingInline(admin.TabularInline):
    model = DispatchPing
    extra = 0
    can_delete = False
    readonly_fields = ("center", "distance_km", "response", "sent_at", "responded_at")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(IncidentReport)
class IncidentReportAdmin(admin.ModelAdmin):
    list_display = ("__str__", "victim_status", "status", "risk_zone", "reporter", "created_at")
    list_filter = ("status", "victim_status")
    inlines = [DispatchPingInline]

    def has_add_permission(self, request):
        # Reports only come from the public form, which checks the pin and finds the zone.
        return False

    def has_change_permission(self, request, obj=None):
        # Read-only: admins can view a report but not move the pin or rewrite it.
        return False

    def has_delete_permission(self, request, obj=None):
        # Incidents are archived, never deleted (US-4.8), so the record is kept.
        return False
