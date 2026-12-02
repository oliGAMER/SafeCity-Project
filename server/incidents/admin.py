from django import forms
from django.contrib import admin
from django.shortcuts import redirect

from cooling_points.models import CoolingCenter

from .models import DispatchPing, DispatchSettings, IncidentReport


class DispatchPingInline(admin.TabularInline):
    model = DispatchPing
    extra = 0
    can_delete = False
    readonly_fields = ("center", "distance_km", "response", "sent_at", "responded_at")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(IncidentReport)
class IncidentReportAdmin(admin.ModelAdmin):
    list_display = ("__str__", "victim_status", "status", "accepted_center", "outcome", "response", "risk_zone", "reporter", "created_at")
    list_filter = ("status", "victim_status", "outcome")

    @admin.display(description="Response time")
    def response(self, obj):
        return obj.response_time_label or "-"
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


class DispatchSettingsForm(forms.ModelForm):
    critical_supplies = forms.MultipleChoiceField(
        choices=CoolingCenter.AMENITY_CHOICES, widget=forms.CheckboxSelectMultiple, required=False,
        help_text="A center running low on any of these is deprioritized or excluded, as chosen below.",
    )

    class Meta:
        model = DispatchSettings
        fields = ["critical_supplies", "low_supply_rule",
                  "anonymous_report_limit", "anonymous_report_window_minutes"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["critical_supplies"] = sorted(self.instance.critical_keys())

    def clean_critical_supplies(self):
        return ",".join(self.cleaned_data["critical_supplies"])


@admin.register(DispatchSettings)
class DispatchSettingsAdmin(admin.ModelAdmin):
    form = DispatchSettingsForm
    fieldsets = [
        ("Routing: centers low on supplies", {"fields": ["critical_supplies", "low_supply_rule"]}),
        ("Spam protection: anonymous emergency reports",
         {"fields": ["anonymous_report_limit", "anonymous_report_window_minutes"]}),
    ]

    def changelist_view(self, request, extra_context=None):
        # One settings record: go straight to it.
        settings_row = DispatchSettings.load()
        return redirect("admin:incidents_dispatchsettings_change", settings_row.pk)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
