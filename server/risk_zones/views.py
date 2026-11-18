from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.decorators import role_required

from .forms import RiskZoneForm
from .models import RiskZone


@role_required("admin")
def zone_list(request):
    zones = RiskZone.objects.filter(is_archived=False).order_by("name")
    return render(request, "risk_zones/zone_list.html", {"zones": zones})


@role_required("admin")
def create_zone(request):
    if request.method == "POST":
        form = RiskZoneForm(request.POST)
        if form.is_valid():
            zone = form.save()
            messages.success(request, f"{zone.name} created.")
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
            form.save()
            messages.success(request, "Changes saved.")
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
