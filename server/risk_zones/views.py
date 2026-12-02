from math import isfinite

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from core.decorators import role_required

from .alerts import (
    check_in_for,
    find_alert_zone,
    nearest_open_center,
    recent_help_requests,
    response_rates as get_response_rates,
)
from .forms import RiskZoneForm
from .history import HistoryFilterForm, history_csv_response, history_queryset, zone_summaries
from .geo import find_overlaps
from .models import CheckIn, RiskZone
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


# How often the heat-risk map asks for fresh data, in milliseconds (US-3.3).
MAP_REFRESH_MS = 10_000


@login_required
@require_GET
def heat_map(request):
    """The heat-risk map: every active zone as a circle colored by severity."""
    return render(
        request,
        "risk_zones/heat_map.html",
        {"refresh_ms": MAP_REFRESH_MS, "severities": RiskZone.SEVERITY_CHOICES},
    )


@login_required
@require_GET
@never_cache
def heat_map_data(request):
    """JSON the map polls: current severity and latest reading of each active zone."""
    zones = []
    for zone in RiskZone.objects.filter(is_archived=False).order_by("name"):
        latitude, longitude = zone.center
        zones.append(
            {
                "id": zone.pk,
                "name": zone.name,
                "latitude": latitude,
                "longitude": longitude,
                "radius_meters": zone.radius_meters,
                "severity": zone.current_severity,
                "severity_label": zone.get_current_severity_display(),
                "heat_index": float(zone.latest_heat_index) if zone.latest_heat_index is not None else None,
                "temperature": float(zone.latest_temperature) if zone.latest_temperature is not None else None,
                "humidity": zone.latest_humidity,
                "weather_updated_at": zone.weather_updated_at.isoformat() if zone.weather_updated_at else None,
            }
        )
    return JsonResponse({"zones": zones})


def _read_point(data):
    """(latitude, longitude) from posted data.

    Returns (None, None) when no location was sent, and False when one was sent but is
    missing a half or is not a real place on Earth.
    """
    if "latitude" not in data and "longitude" not in data:
        return None, None
    try:
        latitude, longitude = float(data["latitude"]), float(data["longitude"])
    except (KeyError, ValueError):
        return False
    if not (isfinite(latitude) and isfinite(longitude)):
        return False
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        return False
    return latitude, longitude


@role_required("worker")
@require_POST
def worker_alert(request):
    """The home page asks here whether to show a heat warning (US-3.4).

    The worker covered by a zone is found from their location when the browser shared it,
    and from the work area on their profile either way. POST rather than GET so the
    location stays out of URLs and server logs, and because the first answer for a new
    warning creates the worker's check-in prompt.
    """
    point = _read_point(request.POST)
    if point is False:
        return JsonResponse({"error": "Send a valid latitude and longitude."}, status=400)
    latitude, longitude = point

    zone, basis = find_alert_zone(latitude, longitude, request.user.work_area)
    if zone is None:
        return JsonResponse({"alert": None})

    origin_lat, origin_lng = (latitude, longitude) if latitude is not None else zone.center
    center, km = nearest_open_center(origin_lat, origin_lng)
    check_in = check_in_for(request.user, zone)
    return JsonResponse(
        {
            "alert": {
                "basis": basis,
                "zone": {
                    "id": zone.pk,
                    "name": zone.name,
                    "severity": zone.current_severity,
                    "severity_label": zone.get_current_severity_display(),
                    "heat_index": float(zone.latest_heat_index) if zone.latest_heat_index is not None else None,
                },
                "center": None
                if center is None
                else {
                    "name": center.name,
                    "address": center.address,
                    "distance_km": round(km, 1),
                    # Measured from the worker, or from the zone's center when only a work area is known.
                    "distance_from": "you" if latitude is not None else "zone_center",
                    "latitude": float(center.latitude),
                    "longitude": float(center.longitude),
                },
                "check_in": {
                    "answered": check_in.answered,
                    "response": check_in.response,
                    "respond_url": reverse("risk_zones:check_in_respond", args=[check_in.pk]),
                },
            }
        }
    )


@role_required("worker")
@require_POST
def respond_to_check_in(request, check_in_id):
    """Log "I'm OK" or "I need help" for one of the worker's own check-ins (US-3.4)."""
    check_in = get_object_or_404(CheckIn, pk=check_in_id, user=request.user)
    answer = request.POST.get("response")
    if answer not in dict(CheckIn.RESPONSE_CHOICES):
        return JsonResponse({"error": "Choose ok or help."}, status=400)
    check_in.record_response(answer)
    return JsonResponse({"answered": True, "response": check_in.response})


@role_required("admin")
@require_GET
def response_rates(request):
    rows, total = get_response_rates()
    return render(
        request,
        "risk_zones/response_rates.html",
        {"rows": rows, "total": total, "help_requests": recent_help_requests()},
    )


HISTORY_PAGE_SIZE = 50


def _history_filters(form):
    """The form's filters as keyword arguments (empty when nothing was chosen)."""
    cleaned = form.cleaned_data
    return {key: cleaned.get(key) for key in ("zone", "start", "end")}


@role_required("admin")
@require_GET
def severity_history(request):
    """Every severity change per zone, filtered by zone and date range (US-3.5)."""
    form = HistoryFilterForm(request.GET or None)
    valid = form.is_valid() if form.is_bound else True
    filters = _history_filters(form) if form.is_bound and valid else {}

    changes = history_queryset(**filters) if valid else history_queryset().none()
    page_obj = Paginator(changes, HISTORY_PAGE_SIZE).get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)
    return render(
        request,
        "risk_zones/history.html",
        {
            "form": form,
            "page_obj": page_obj,
            "summaries": zone_summaries(changes) if valid else [],
            "query": params.urlencode(),
        },
    )


@role_required("admin")
@require_GET
def severity_history_export(request):
    """The same filtered history as a CSV download (US-3.5)."""
    form = HistoryFilterForm(request.GET)
    if not form.is_valid():
        # Send them back to the page, which shows what is wrong with the filters.
        return redirect(f"{reverse('risk_zones:severity_history')}?{request.GET.urlencode()}")
    return history_csv_response(history_queryset(**_history_filters(form)))
