"""Distance and overlap checks for circular risk zones (plain Python, no spatial database)."""
import math

EARTH_RADIUS_METERS = 6_371_000


def distance_meters(lat1, lng1, lat2, lng2):
    """Great-circle distance between two points (haversine formula)."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = phi2 - phi1
    d_lambda = math.radians(lng2 - lng1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_METERS * math.asin(math.sqrt(a))


def zones_overlap(zone_a, zone_b):
    """True when the two circles intersect (or one sits inside the other)."""
    lat_a, lng_a = zone_a.center
    lat_b, lng_b = zone_b.center
    gap = distance_meters(lat_a, lng_a, lat_b, lng_b)
    return gap < zone_a.radius_meters + zone_b.radius_meters


def find_overlaps(zones):
    """Map each zone's pk to the list of other zones whose circle intersects it."""
    zones = list(zones)
    overlaps = {zone.pk: [] for zone in zones}
    for i, zone_a in enumerate(zones):
        for zone_b in zones[i + 1:]:
            if zones_overlap(zone_a, zone_b):
                overlaps[zone_a.pk].append(zone_b)
                overlaps[zone_b.pk].append(zone_a)
    return overlaps
