"""Heat warnings and check-in prompts for workers (US-3.4)."""
import re

from core.geo import distance_km
from cooling_points.models import CoolingCenter
from django.db import transaction
from django.db.models import Count, Q

from .geo import zone_contains
from .models import CheckIn, RiskZone

# Zones at these levels warn workers inside them. Higher number = more severe.
ALERT_RANK = {"warning": 1, "emergency": 2}


def work_area_matches(zone, work_area):
    """True when the worker's saved work area (free text) names the zone, e.g. "Lyari Town" for Lyari."""
    name = zone.name.strip()
    return bool(name) and bool(re.search(rf"(?<!\w){re.escape(name)}(?!\w)", work_area or "", re.IGNORECASE))


def find_alert_zone(latitude=None, longitude=None, work_area=""):
    """The most severe Warning or Emergency zone that covers this worker, as (zone, basis).

    A zone covers a worker when their location is inside its circle (basis "location")
    or their saved work area names it (basis "work_area"). Returns (None, None) if none does.
    """
    zones = RiskZone.objects.filter(is_archived=False, current_severity__in=ALERT_RANK)
    best, best_key, best_basis = None, None, None
    for zone in zones:
        if latitude is not None and zone_contains(zone, latitude, longitude):
            basis = "location"
        elif work_area_matches(zone, work_area):
            basis = "work_area"
        else:
            continue
        key = (ALERT_RANK[zone.current_severity], basis == "location")
        if best_key is None or key > best_key:
            best, best_key, best_basis = zone, key, basis
    return best, best_basis


def nearest_open_center(latitude, longitude):
    """(center, distance in km) of the nearest approved, Open center with room, or (None, None).

    The distance is from the given point (the worker, or the zone's center when only a work area is known).

    Uses the same rule as dispatch (US-2.4), so a Full or Closed center is never suggested.
    """
    best, best_km = None, None
    for center in CoolingCenter.objects.available_for_dispatch():
        km = distance_km(latitude, longitude, center.latitude, center.longitude)
        if best_km is None or km < best_km:
            best, best_km = center, km
    return best, best_km


def check_in_for(user, zone):
    """The worker's check-in for this zone's current severity episode, created on first sight.

    A worker is prompted once each time the zone reaches its current level (US-3.3 keeps
    that history, including levels set by hand in Django admin), not on every page load.

    The zone row is locked while we look and create, so two requests at the same moment
    (say, two open tabs) take turns and the second one finds the first one's prompt.
    """
    with transaction.atomic():
        zone = RiskZone.objects.select_for_update().get(pk=zone.pk)  # fresh copy, and the lock
        existing = CheckIn.objects.filter(user=user, zone=zone, severity=zone.current_severity)
        latest_change = zone.severity_changes.filter(new_severity=zone.current_severity).first()
        if latest_change:
            existing = existing.filter(prompted_at__gte=latest_change.changed_at)
        check_in = existing.first()
        if check_in is None:
            check_in = CheckIn.objects.create(user=user, zone=zone, severity=zone.current_severity)
    return check_in


def recent_help_requests(limit=10):
    """The latest "I need help" answers, newest first, so admins can see who asked."""
    return list(
        CheckIn.objects.filter(response="help")
        .select_related("user", "zone")
        .order_by("-responded_at", "-id")[:limit]
    )


def response_rates():
    """Per-zone check-in counts and response rates, plus an overall row (for admins)."""
    rows = list(
        CheckIn.objects.values("zone_id", "zone__name")
        .annotate(
            prompted=Count("id"),
            responded=Count("id", filter=~Q(response="")),
            ok=Count("id", filter=Q(response="ok")),
            need_help=Count("id", filter=Q(response="help")),
        )
        .order_by("zone__name")
    )
    for row in rows:
        row["rate"] = _percent(row["responded"], row["prompted"])
    total = {key: sum(row[key] for row in rows) for key in ("prompted", "responded", "ok", "need_help")}
    total["rate"] = _percent(total["responded"], total["prompted"])
    return rows, total


def _percent(part, whole):
    return round(100 * part / whole) if whole else 0
