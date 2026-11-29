"""Route a new emergency to the nearest cooling centers that can help (US-4.2)."""
from decimal import Decimal

from cooling_points.models import CoolingCenter
from core.geo import distance_km

from .models import DispatchPing

# How many centers are pinged for each emergency (Deliverable 2: the 3 nearest).
PINGS_PER_INCIDENT = 3


def route_incident(report):
    """Ping up to PINGS_PER_INCIDENT nearest available centers; return the pings, nearest first.

    Starts from CoolingCenter.objects.available_for_dispatch() (approved, not archived,
    Open and below capacity), so Full and Closed centers are never pinged. If fewer are
    available, only those are pinged. If none are, nothing is created and the reporter's
    page tells them to call emergency services. Only centers run by a volunteer are pinged,
    since only volunteers can see the requests page.
    """
    centers = list(CoolingCenter.objects.available_for_dispatch().filter(manager__role="volunteer"))
    for center in centers:
        center.distance_km = distance_km(report.latitude, report.longitude, center.latitude, center.longitude)
    nearest = sorted(centers, key=lambda center: center.distance_km)[:PINGS_PER_INCIDENT]
    return [
        DispatchPing.objects.create(
            incident=report, center=center, distance_km=Decimal(f"{center.distance_km:.2f}")
        )
        for center in nearest
    ]
