"""Historical severity per zone (US-3.5): filters, per-zone summary and CSV export.

Everything here reads the SeverityChange rows that US-3.3 writes each time a zone's
severity level changes.
"""
import csv
from datetime import datetime, time, timedelta

from django import forms
from django.db.models import Count, Max, Q
from django.http import HttpResponse
from django.utils import timezone

from core.forms import BootstrapFormMixin

from .models import RiskZone, SeverityChange

SEVERITY_LABELS = dict(RiskZone.SEVERITY_CHOICES)
CSV_HEADER = ["Zone", "Changed at", "Previous severity", "New severity", "Heat index (C)"]


class HistoryFilterForm(BootstrapFormMixin, forms.Form):
    """Zone and date range for the history page and its CSV export. Every field is optional."""

    zone = forms.ModelChoiceField(
        RiskZone.objects.order_by("name"), required=False, empty_label="All zones", label="Zone"
    )
    start = forms.DateField(
        required=False, label="From",
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    end = forms.DateField(
        required=False, label="To",
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Archived zones keep their history, so they stay selectable.
        self.fields["zone"].label_from_instance = (
            lambda zone: f"{zone.name} (archived)" if zone.is_archived else zone.name
        )

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start"), cleaned.get("end")
        if start and end and start > end:
            raise forms.ValidationError("The start date must be on or before the end date.")
        return cleaned


def _start_of_day(day):
    return timezone.make_aware(datetime.combine(day, time.min))


def history_queryset(zone=None, start=None, end=None):
    """Severity changes, newest first. `start` and `end` are dates, both days included."""
    changes = SeverityChange.objects.select_related("zone")
    if zone:
        changes = changes.filter(zone=zone)
    if start:
        changes = changes.filter(changed_at__gte=_start_of_day(start))
    if end:
        changes = changes.filter(changed_at__lt=_start_of_day(end + timedelta(days=1)))
    return changes


def zone_summaries(changes):
    """One row per zone: how often it reached each level, its peak, and its last change.

    Zones that reach Warning or Emergency again and again are the recurring heat islands.
    """
    rows = list(
        changes.order_by()
        .values("zone_id", "zone__name", "zone__is_archived")
        .annotate(
            total=Count("id"),
            reached_watch=Count("id", filter=Q(new_severity="watch")),
            reached_warning=Count("id", filter=Q(new_severity="warning")),
            reached_emergency=Count("id", filter=Q(new_severity="emergency")),
            peak_heat_index=Max("heat_index"),
            last_change=Max("changed_at"),
        )
        .order_by("zone__name")
    )
    for row in rows:
        if row["reached_emergency"]:
            row["peak"] = "emergency"
        elif row["reached_warning"]:
            row["peak"] = "warning"
        elif row["reached_watch"]:
            row["peak"] = "watch"
        else:
            row["peak"] = "none"
        row["peak_label"] = SEVERITY_LABELS[row["peak"]]
    return rows


def _csv_safe(text):
    """Stop a zone name that starts with = + - @ from running as a spreadsheet formula."""
    text = str(text)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def history_csv_response(changes):
    """The given changes as a downloadable CSV (UTF-8 with a BOM so Excel reads names correctly)."""
    filename = f"severity-history-{timezone.localdate().isoformat()}.csv"
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(CSV_HEADER)
    for change in changes.iterator():
        writer.writerow(
            [
                _csv_safe(change.zone.name),
                timezone.localtime(change.changed_at).strftime("%Y-%m-%d %H:%M:%S"),
                SEVERITY_LABELS[change.old_severity],
                SEVERITY_LABELS[change.new_severity],
                "" if change.heat_index is None else change.heat_index,
            ]
        )
    return response
