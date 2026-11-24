from django.contrib import admin

from .models import IncidentReport


@admin.register(IncidentReport)
class IncidentReportAdmin(admin.ModelAdmin):
    list_display = ("__str__", "victim_status", "status", "risk_zone", "reporter", "created_at")
    list_filter = ("status", "victim_status")
    readonly_fields = ("public_id", "created_at")

    def has_delete_permission(self, request, obj=None):
        # Incidents are archived, never deleted (US-4.8), so the record is kept.
        return False
