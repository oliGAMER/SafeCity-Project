from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

MIN_RADIUS_METERS = 100
MAX_RADIUS_METERS = 25000


class RiskZone(models.Model):
    """A circular area of the city (center point + radius) that gets a heat severity level."""

    SEVERITY_CHOICES = [
        ("none", "None"),
        ("watch", "Watch"),
        ("warning", "Warning"),
        ("emergency", "Emergency"),
    ]

    name = models.CharField(max_length=100)
    center_latitude = models.DecimalField(
        max_digits=9, decimal_places=6,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    center_longitude = models.DecimalField(
        max_digits=9, decimal_places=6,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    radius_meters = models.PositiveIntegerField(
        validators=[MinValueValidator(MIN_RADIUS_METERS), MaxValueValidator(MAX_RADIUS_METERS)],
    )
    current_severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default="none")
    latest_heat_index = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    # Last weather reading stored by `manage.py fetch_weather` (US-3.2).
    latest_temperature = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    latest_humidity = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(100)]
    )
    weather_updated_at = models.DateTimeField(null=True, blank=True)
    is_archived = models.BooleanField(default=False)

    @property
    def center(self):
        """(latitude, longitude) as floats."""
        return float(self.center_latitude), float(self.center_longitude)

    def __str__(self):
        return self.name


class SeverityChange(models.Model):
    """One change of a zone's severity level, kept as history (US-3.3)."""

    zone = models.ForeignKey(RiskZone, on_delete=models.PROTECT, related_name="severity_changes")
    old_severity = models.CharField(max_length=10, choices=RiskZone.SEVERITY_CHOICES)
    new_severity = models.CharField(max_length=10, choices=RiskZone.SEVERITY_CHOICES)
    heat_index = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    changed_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-changed_at", "-id"]

    def __str__(self):
        return f"{self.zone.name}: {self.old_severity} -> {self.new_severity}"
