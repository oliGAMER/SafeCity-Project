from django.core.exceptions import ValidationError
from django.db import models


class RiskZone(models.Model):
    SEVERITY_CHOICES = [
        ("none", "None"),
        ("watch", "Watch"),
        ("warning", "Warning"),
        ("emergency", "Emergency"),
    ]

    name = models.CharField(max_length=100)
    # Polygon corners as a list of [lat, lng] pairs, e.g. [[24.86, 67.00], [24.87, 67.02], [24.85, 67.03]]
    boundary = models.JSONField()
    current_severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default="none")
    latest_heat_index = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    is_archived = models.BooleanField(default=False)

    def clean(self):
        super().clean()
        points = self.boundary
        if not isinstance(points, list) or len(points) < 3:
            raise ValidationError({"boundary": "Draw at least 3 points."})
        for point in points:
            valid = (
                isinstance(point, (list, tuple))
                and len(point) == 2
                and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in point)
                and -90 <= point[0] <= 90
                and -180 <= point[1] <= 180
            )
            if not valid:
                raise ValidationError({"boundary": "The boundary contains an invalid point."})

    @property
    def center(self):
        """Average of the corners. US-3.2 uses this as the weather query point."""
        lats = [p[0] for p in self.boundary]
        lngs = [p[1] for p in self.boundary]
        return sum(lats) / len(lats), sum(lngs) / len(lngs)

    def __str__(self):
        return self.name
