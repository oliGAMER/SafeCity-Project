"""Weather ingestion for risk zones (US-3.2).

Fetches the current temperature and humidity for a zone's center point from
Open-Meteo (free, no API key) and turns them into a heat index.
"""
import json
import logging
import urllib.parse
import urllib.request
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from .models import RiskZone
from .severity import apply_severity

logger = logging.getLogger(__name__)

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT_SECONDS = 10


class WeatherError(Exception):
    """The weather API did not give us a usable reading."""


def heat_index_celsius(temp_c, humidity):
    """Heat index ("feels like" temperature) in °C from air temperature and relative humidity %.

    Uses the US National Weather Service formula, which works in °F internally.
    """
    t = temp_c * 9 / 5 + 32
    rh = humidity
    simple = 0.5 * (t + 61.0 + (t - 68.0) * 1.2 + rh * 0.094)
    if (simple + t) / 2 < 80:
        hi = simple
    else:
        hi = (
            -42.379
            + 2.04901523 * t
            + 10.14333127 * rh
            - 0.22475541 * t * rh
            - 0.00683783 * t * t
            - 0.05481717 * rh * rh
            + 0.00122874 * t * t * rh
            + 0.00085282 * t * rh * rh
            - 0.00000199 * t * t * rh * rh
        )
        if rh < 13 and 80 <= t <= 112:
            hi -= ((13 - rh) / 4) * ((17 - abs(t - 95)) / 17) ** 0.5
        elif rh > 85 and 80 <= t <= 87:
            hi += ((rh - 85) / 10) * ((87 - t) / 5)
    return round((hi - 32) * 5 / 9, 2)


def fetch_current_weather(latitude, longitude):
    """Return (temperature in °C, relative humidity %) for a point, or raise WeatherError."""
    query = urllib.parse.urlencode(
        {
            "latitude": round(latitude, 4),
            "longitude": round(longitude, 4),
            "current": "temperature_2m,relative_humidity_2m",
        }
    )
    try:
        with urllib.request.urlopen(f"{OPEN_METEO_URL}?{query}", timeout=TIMEOUT_SECONDS) as response:
            data = json.load(response)
        temperature = float(data["current"]["temperature_2m"])
        humidity = float(data["current"]["relative_humidity_2m"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        # OSError covers no network, timeouts and HTTP errors; the rest cover a bad response.
        raise WeatherError(str(exc)) from exc

    if not (-90 <= temperature <= 60 and 0 <= humidity <= 100):
        raise WeatherError(f"Unrealistic reading: {temperature} C, {humidity}%")
    return temperature, humidity


def update_zone_weather(zone):
    """Fetch and store the latest reading for one zone.

    If the weather API fails this raises WeatherError and leaves the zone's last
    reading (and its timestamp) untouched, so the app can keep showing it with its age.
    After a successful fetch the zone's severity is recalculated (US-3.3).
    """
    latitude, longitude = zone.center
    temperature, humidity = fetch_current_weather(latitude, longitude)

    with transaction.atomic():
        zone.latest_temperature = Decimal(str(round(temperature, 1)))
        zone.latest_humidity = round(humidity)
        zone.latest_heat_index = Decimal(str(heat_index_celsius(temperature, humidity)))
        zone.weather_updated_at = timezone.now()
        zone.save(
            update_fields=[
                "latest_temperature",
                "latest_humidity",
                "latest_heat_index",
                "weather_updated_at",
            ]
        )
        apply_severity(zone)
    return zone


def refresh_all_zones():
    """Update every active zone, one at a time.

    Returns (updated, failed): a list of zones, and a list of (zone, message) pairs.
    A zone that fails is logged and keeps its last reading; the others still update.
    """
    updated, failed = [], []
    for zone in RiskZone.objects.filter(is_archived=False).order_by("id"):
        try:
            update_zone_weather(zone)
        except WeatherError as exc:
            logger.warning("Weather update failed for zone %s (id %s): %s", zone.name, zone.pk, exc)
            failed.append((zone, str(exc)))
        else:
            updated.append(zone)
    return updated, failed