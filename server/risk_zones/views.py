from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.decorators import role_required

from .forms import RiskZoneForm
from .geo import find_overlaps
from .models import RiskZone
from .weather import refresh_all_zones


def warn_if_overlapping(request, zone):
    """Flag a saved zone whose circle intersects another active zone (it is still saved)."""
    active = RiskZone.objects.filter(is_archived=False)
    others = find_overlaps(active).get(zone.pk, [])
    if others:
        names = ", ".join(other.name for other in others)
        messages.warning(
            request,
            f"{zone.name} overlaps with {names}. Check that the zones are meant to cover the same area.",
        )


@role_required("admin")
def zone_list(request):
    zones = list(RiskZone.objects.filter(is_archived=False).order_by("name"))
    overlaps = find_overlaps(zones)
    for zone in zones:
        zone.overlaps = overlaps[zone.pk]
    return render(request, "risk_zones/zone_list.html", {"zones": zones})


@role_required("admin")
def create_zone(request):
    if request.method == "POST":
        form = RiskZoneForm(request.POST)
        if form.is_valid():
            zone = form.save()
            messages.success(request, f"{zone.name} created.")
            warn_if_overlapping(request, zone)
            return redirect("risk_zones:zone_list")
    else:
        form = RiskZoneForm()
    return render(request, "risk_zones/zone_form.html", {"form": form})


@role_required("admin")
def edit_zone(request, zone_id):
    zone = get_object_or_404(RiskZone, pk=zone_id, is_archived=False)
    if request.method == "POST":
        form = RiskZoneForm(request.POST, instance=zone)
        if form.is_valid():
            zone = form.save()
            messages.success(request, "Changes saved.")
            warn_if_overlapping(request, zone)
            return redirect("risk_zones:zone_list")
    else:
        form = RiskZoneForm(instance=zone)
    return render(request, "risk_zones/zone_form.html", {"form": form, "zone": zone})


@role_required("admin")
@require_POST
def archive_zone(request, zone_id):
    zone = get_object_or_404(RiskZone, pk=zone_id, is_archived=False)
    zone.is_archived = True
    zone.save(update_fields=["is_archived"])
    messages.success(request, f"{zone.name} archived.")
    return redirect("risk_zones:zone_list")


@role_required("admin")
@require_POST
def refresh_weather(request):
    updated, failed = refresh_all_zones()
    if not updated and not failed:
        messages.info(request, "There are no risk zones to refresh.")
    elif not updated:
        messages.error(request, "Could not reach the weather service. The last readings were kept.")
    elif failed:
        names = ", ".join(zone.name for zone, _ in failed)
        messages.warning(
            request,
            f"Weather updated for {len(updated)} zone(s). Failed for: {names}. "
            "Their last readings were kept.",
        )
    else:
        messages.success(request, f"Weather updated for {len(updated)} zone(s).")
    return redirect("risk_zones:zone_list")
