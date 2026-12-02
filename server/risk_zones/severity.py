"""Heat severity for risk zones (US-3.3).

A zone's severity comes from its latest heat index, using the US National Weather
Service heat-index categories (converted from °F to °C):

    NWS category       Heat index        Our severity
    Caution            below 90 °F       none   (below 32.2 °C)
    Extreme Caution    90 - 102 °F       watch
    Danger             103 - 124 °F      warning
    Extreme Danger     125 °F and above  emergency

To change the cut-offs, edit HEAT_INDEX_THRESHOLDS only; everything else reads it.
"""
from decimal import Decimal

from .models import SeverityChange

# (minimum heat index in °C, severity), highest first.
HEAT_INDEX_THRESHOLDS = [
    (Decimal("51.7"), "emergency"),  # 125 °F
    (Decimal("39.4"), "warning"),    # 103 °F
    (Decimal("32.2"), "watch"),      # 90 °F
]


def severity_for_heat_index(heat_index):
    """The severity level for a heat index in °C. No reading (None) means "none"."""
    if heat_index is None:
        return "none"
    heat_index = Decimal(str(heat_index))
    for minimum, severity in HEAT_INDEX_THRESHOLDS:
        if heat_index >= minimum:
            return severity
    return "none"


def record_change(zone, old, new):
    """Write the history row for a zone whose level went from `old` to `new` (with the current heat index)."""
    return SeverityChange.objects.create(
        zone=zone, old_severity=old, new_severity=new, heat_index=zone.latest_heat_index
    )


def apply_severity(zone):
    """Set the zone's severity from its latest heat index.

    When the level changes, the zone is saved and a SeverityChange row (with a
    timestamp) is written. Returns that row, or None if nothing changed.
    """
    new = severity_for_heat_index(zone.latest_heat_index)
    old = zone.current_severity
    if new == old:
        return None
    zone.current_severity = new
    zone.save(update_fields=["current_severity"])
    return record_change(zone, old, new)
