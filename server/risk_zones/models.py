from django.conf import settings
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


class CheckIn(models.Model):
    """A heat check-in prompt shown to a worker, and their answer (US-3.4).

    A row is created when the prompt is first shown, so response rate is
    answered prompts divided by all prompts.
    """

    RESPONSE_CHOICES = [
        ("ok", "I'm OK"),
        ("help", "I need help"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="heat_check_ins",
    )
    zone = models.ForeignKey(RiskZone, on_delete=models.PROTECT, related_name="check_ins")
    severity = models.CharField(max_length=10, choices=RiskZone.SEVERITY_CHOICES)
    prompted_at = models.DateTimeField(default=timezone.now, db_index=True)
    response = models.CharField(max_length=10, choices=RESPONSE_CHOICES, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-prompted_at", "-id"]

    @property
    def answered(self):
        return bool(self.response)

    def record_response(self, response):
        """Save the worker's answer. Only the first answer counts; returns True if it was saved."""
        saved = CheckIn.objects.filter(pk=self.pk, response="").update(
            response=response, responded_at=timezone.now()
        )
        self.refresh_from_db()
        return bool(saved)

    def __str__(self):
        return f"{self.zone.name} {self.severity}: {self.response or 'no answer'}"
