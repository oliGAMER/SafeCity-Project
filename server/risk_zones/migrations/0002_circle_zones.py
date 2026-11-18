"""Switch risk zones from polygons to circles (center point + radius).

Existing polygon zones are converted: the center is the average of the corners and
the radius reaches the farthest corner.
"""
import math
from decimal import Decimal

import django.core.validators
from django.db import migrations, models


def _distance_m(lat1, lng1, lat2, lng2):
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    a = (
        math.sin((phi2 - phi1) / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    )
    return 2 * 6_371_000 * math.asin(math.sqrt(a))


def polygon_to_circle(apps, schema_editor):
    RiskZone = apps.get_model("risk_zones", "RiskZone")
    for zone in RiskZone.objects.all():
        points = zone.boundary
        if not isinstance(points, list) or not points:
            continue
        lat = sum(p[0] for p in points) / len(points)
        lng = sum(p[1] for p in points) / len(points)
        radius = max(_distance_m(lat, lng, p[0], p[1]) for p in points)
        zone.center_latitude = Decimal(f"{lat:.6f}")
        zone.center_longitude = Decimal(f"{lng:.6f}")
        zone.radius_meters = int(min(25000, max(100, round(radius))))
        zone.save(update_fields=["center_latitude", "center_longitude", "radius_meters"])


class Migration(migrations.Migration):

    dependencies = [
        ("risk_zones", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="riskzone",
            name="center_latitude",
            field=models.DecimalField(
                decimal_places=6, default=0, max_digits=9,
                validators=[
                    django.core.validators.MinValueValidator(-90),
                    django.core.validators.MaxValueValidator(90),
                ],
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="riskzone",
            name="center_longitude",
            field=models.DecimalField(
                decimal_places=6, default=0, max_digits=9,
                validators=[
                    django.core.validators.MinValueValidator(-180),
                    django.core.validators.MaxValueValidator(180),
                ],
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="riskzone",
            name="radius_meters",
            field=models.PositiveIntegerField(
                default=1000,
                validators=[
                    django.core.validators.MinValueValidator(100),
                    django.core.validators.MaxValueValidator(25000),
                ],
            ),
            preserve_default=False,
        ),
        migrations.RunPython(polygon_to_circle, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="riskzone",
            name="boundary",
        ),
    ]
