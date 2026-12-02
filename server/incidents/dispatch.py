"""Route a new emergency to the nearest cooling centers that can help (US-4.2)."""
from decimal import Decimal

from cooling_points.models import CoolingCenter
from core.geo import distance_km

from .models import DispatchPing, DispatchSettings

# How many centers are pinged for each emergency (Deliverable 2: the 3 nearest).
PINGS_PER_INCIDENT = 3


def route_incident(report):
    """Ping up to PINGS_PER_INCIDENT available centers, nearest first; return the pings.

    Starts from CoolingCenter.objects.available_for_dispatch() (approved, not archived,
    Open and below capacity). Only centers run by a volunteer are pinged, since only
    volunteers can see the requests page. A center running low on a supply an admin marked
    critical is pinged last, or never, depending on the admin's rule in Dispatch settings (US-2.5).
    If none are left, nothing is created and the reporter is told to call emergency services.
    Centers already asked about this report are skipped, so "Try again" (US-4.3) only asks new ones.
    """
    rules = DispatchSettings.load()
    critical = rules.critical_keys()
    centers = list(
        CoolingCenter.objects.available_for_dispatch()
        .filter(manager__role="volunteer")
        .exclude(dispatch_pings__incident=report)
    )
    for center in centers:
        center.distance_km = distance_km(report.latitude, report.longitude, center.latitude, center.longitude)
        center.critically_low = bool(critical & center.low_supply_keys())
    if rules.low_supply_rule == DispatchSettings.LowSupplyRule.EXCLUDE:
        centers = [center for center in centers if not center.critically_low]
    nearest = sorted(centers, key=lambda center: (center.critically_low, center.distance_km))
    return [
        DispatchPing.objects.create(
            incident=report, center=center, distance_km=Decimal(f"{center.distance_km:.2f}")
        )
        for center in nearest[:PINGS_PER_INCIDENT]
    ]
