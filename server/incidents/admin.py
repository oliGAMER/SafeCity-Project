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
    readonly_fields = ("public_id", "created_at")
    inlines = [DispatchPingInline]

    def has_delete_permission(self, request, obj=None):
        # Incidents are archived, never deleted (US-4.8), so the record is kept.
        return False
