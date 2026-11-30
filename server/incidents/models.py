import uuid

from django.conf import settings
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
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    # Filled in by later stories: US-4.3 (accept) and US-4.5 (resolve).
    accepted_center = models.ForeignKey(
        "cooling_points.CoolingCenter", null=True, blank=True,
        on_delete=models.PROTECT, related_name="accepted_incidents",
    )
    response_type = models.CharField(max_length=10, choices=ResponseType.choices, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    outcome = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Report #{self.pk}"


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
