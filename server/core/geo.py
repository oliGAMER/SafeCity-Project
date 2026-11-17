"""Distance between two points on the map.

Sorts cooling centers by distance (US-2.6). Risk zones (US-3.1) and
dispatch (US-4.2) can use it too, so all three agree on distances.
"""
from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_KM = 6371.0


def distance_km(lat1, lng1, lat2, lng2):
    """Straight-line distance in kilometres between two points (Haversine formula).

    Accepts numbers, strings or Decimals, so model fields can be passed in directly.
    """
    lat1, lng1, lat2, lng2 = (radians(float(value)) for value in (lat1, lng1, lat2, lng2))
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lng2 - lng1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(a))
