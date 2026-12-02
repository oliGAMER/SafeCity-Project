"""Overlap checks for circular risk zones (plain Python, no spatial database)."""
from core.geo import distance_km


def zones_overlap(zone_a, zone_b):
    """True when the two circles intersect (or one sits inside the other)."""
    lat_a, lng_a = zone_a.center
    lat_b, lng_b = zone_b.center
    gap_meters = distance_km(lat_a, lng_a, lat_b, lng_b) * 1000
    return gap_meters < zone_a.radius_meters + zone_b.radius_meters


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


def zone_contains(zone, latitude, longitude):
    """True when the point is inside the zone's circle."""
    center_lat, center_lng = zone.center
    return distance_km(center_lat, center_lng, latitude, longitude) * 1000 <= zone.radius_meters
