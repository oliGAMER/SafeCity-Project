from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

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
    is_archived = models.BooleanField(default=False)

    @property
    def center(self):
        """(latitude, longitude) as floats."""
        return float(self.center_latitude), float(self.center_longitude)

    def __str__(self):
        return self.name