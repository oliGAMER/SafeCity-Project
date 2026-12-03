import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from core.geo import distance_km


class IncidentReport(models.Model):
    """A heat emergency reported by a worker or a bystander (US-4.1). Fields follow the ERD."""

    class VictimStatus(models.TextChoices):
        CONSCIOUS = "conscious", "Conscious"
        UNCONSCIOUS = "unconscious", "Unconscious"
        NEEDS_TRANSPORT = "needs_transport", "Needs transport"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        ACCEPTED = "accepted", "Accepted"
        RESOLVED = "resolved", "Resolved"
        ARCHIVED = "archived", "Archived"

    class ResponseType(models.TextChoices):
        DISPATCH = "dispatch", "Team sent to the location"
        ON_SITE = "on_site", "Received at the center"

    class Outcome(models.TextChoices):
        # Fixed categories, so outcomes can be counted and used as data later (US-4.5).
        RECOVERED = "recovered", "Safe: recovered on site"
        HOSPITAL = "hospital", "Taken to hospital"
        HANDED_OVER = "handed_over", "Handed over to Rescue 1122 or Edhi"
        NOT_FOUND = "not_found", "Person not found"

    # The reporter's status page uses this in its address instead of the report number,
    # so nobody can find other people's reports by guessing numbers (privacy NFR).
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    # Empty for bystanders without an account.
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="incident_reports",
    )
    # The risk zone the pin falls in, if any (zones are archived, never deleted).
    risk_zone = models.ForeignKey(
        "risk_zones.RiskZone", null=True, blank=True,
        on_delete=models.PROTECT, related_name="incidents",
    )
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    victim_status = models.CharField(max_length=20, choices=VictimStatus.choices)
    note = models.CharField(max_length=280, blank=True)
    # Optional number to call the reporter back on (decided on #29, added with US-4.3).
    # Only the centers asked to help and admins see it, like the exact location.
    reporter_contact = models.CharField("callback number", max_length=20, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    # Filled in when a center accepts (US-4.3) and when it resolves the report (US-4.5).
    accepted_center = models.ForeignKey(
        "cooling_points.CoolingCenter", null=True, blank=True,
        on_delete=models.PROTECT, related_name="accepted_incidents",
    )
    response_type = models.CharField(max_length=10, choices=ResponseType.choices, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    outcome = models.CharField(max_length=200, choices=Outcome.choices, blank=True)
    # Saved when the report is resolved. As the ERD notes define it: the accepting ping's
    # responded_at minus created_at, i.e. how long it took a center to take the report.
    response_time = models.DurationField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Report #{self.pk}"

    @property
    def progress_label(self):
        """Where the report stands, in one line for the reporter's lists (My reports, Home)."""
        if self.status == self.Status.ACCEPTED and self.accepted_center_id:
            return f"Help is coming: {self.accepted_center.name} accepted it."
        if self.status == self.Status.RESOLVED:
            return f"Resolved: {self.get_outcome_display() or 'closed by the center'}."
        if self.status == self.Status.ARCHIVED:
            return "Closed."
        return "Waiting for a center to accept."

    @property
    def response_time_label(self):
        """The response time for people to read, e.g. "18 min" ("" before the report is resolved)."""
        if self.response_time is None:
            return ""
        minutes = round(self.response_time.total_seconds() / 60)
        return "under 1 min" if minutes < 1 else f"{minutes} min"


def zone_for_point(latitude, longitude):
    """The active risk zone whose circle contains the point, or None.
    If circles overlap, the smallest (most local) zone wins."""
    from risk_zones.models import RiskZone

    containing = [
        zone for zone in RiskZone.objects.filter(is_archived=False)
        if distance_km(latitude, longitude, zone.center_latitude, zone.center_longitude) * 1000
        <= zone.radius_meters
    ]
    return min(containing, key=lambda zone: zone.radius_meters, default=None)


class DispatchPing(models.Model):
    """One cooling center asked to help with one emergency (US-4.2). Fields follow the ERD.

    Routing creates a ping for each of the nearest available centers. US-4.3 records
    the center's answer; when one center accepts, the others' pings expire.
    """

    class Response(models.TextChoices):
        PENDING = "pending", "Waiting for an answer"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"
        EXPIRED = "expired", "Taken by another center"

    incident = models.ForeignKey(IncidentReport, on_delete=models.PROTECT, related_name="pings")
    center = models.ForeignKey(
        "cooling_points.CoolingCenter", on_delete=models.PROTECT, related_name="dispatch_pings",
    )
    # Distance from the center to the person when the ping was sent, shown to the volunteer.
    distance_km = models.DecimalField(max_digits=6, decimal_places=2)
    response = models.CharField(max_length=10, choices=Response.choices, default=Response.PENDING)
    sent_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["distance_km"]
        constraints = [
            # A center is never pinged twice for the same emergency.
            models.UniqueConstraint(fields=["incident", "center"], name="one_ping_per_center_per_incident"),
        ]

    def __str__(self):
        return f"{self.incident} → {self.center}"


class DispatchSettings(models.Model):
    """Routing rules an admin chooses for centers running low on supplies (US-2.5).

    There is only ever one row: use DispatchSettings.load().
    """

    class LowSupplyRule(models.TextChoices):
        DEPRIORITIZE = "deprioritize", "Deprioritized: pinged last, only if fewer than 3 better centers"
        EXCLUDE = "exclude", "Excluded: never pinged"

    # Amenity keys, e.g. "water,first_aid". A center low on any of these follows the rule below.
    critical_supplies = models.CharField(max_length=200, blank=True, default="water,first_aid")
    low_supply_rule = models.CharField(
        max_length=20, choices=LowSupplyRule.choices, default=LowSupplyRule.DEPRIORITIZE,
    )
    # Spam protection for anonymous emergency reports (decided 28 Nov). 0 turns the limit off.
    anonymous_report_limit = models.PositiveSmallIntegerField(
        default=20,
        help_text="Anonymous reports allowed from one network within the time below. 0 turns the limit off.",
    )
    anonymous_report_window_minutes = models.PositiveSmallIntegerField(
        default=10, validators=[MinValueValidator(1)],
        help_text="How long the time window is, in minutes.",
    )

    class Meta:
        verbose_name = verbose_name_plural = "dispatch settings"

    def __str__(self):
        return "Dispatch settings"

    @classmethod
    def load(cls):
        settings_row, _ = cls.objects.get_or_create(pk=1)
        return settings_row

    def critical_keys(self):
        return {key for key in self.critical_supplies.split(",") if key}
