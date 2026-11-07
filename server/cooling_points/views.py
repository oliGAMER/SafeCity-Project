from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.contrib import messages
from core.decorators import role_required
from .forms import CoolingCenterRegistrationForm
from .models import CoolingCenter


@role_required("volunteer")
def register_cooling_center(request):

    if request.method == "POST":
        form = CoolingCenterRegistrationForm(request.POST)

        if form.is_valid():
            center = form.save(commit=False)

            center.manager = request.user
            center.approval_status = "pending"
            center.status = "closed"
            center.current_occupancy = 0
            center.is_archived = False

            center.save()

            messages.success(
                request,
                "Cooling center submitted for approval."
            )

            return redirect("/")

    else:
        form = CoolingCenterRegistrationForm()

    return render(
        request,
        "cooling_points/register.html",
        {"form": form}
    )

@role_required("admin")
def pending_cooling_centers(request):
    pending_centers = CoolingCenter.objects.filter(
        approval_status="pending",
        is_archived=False
    ).order_by("id")

    context = {
        "pending_centers":pending_centers
    }

    return render(
        request, 
        "cooling_points/pending_centers.html",
        context
    )

@role_required("admin")
@require_POST
def approve_cooling_center(request, center_id):
    center = get_object_or_404(
        CoolingCenter, 
        pk = center_id,
        approval_status="pending",
        is_archived=False
    )
    center.approval_status="approved"
    center.save(update_fields=["approval_status"])
    return redirect("cooling_points:pending_cooling_centers")

@role_required("admin")
@require_POST
def reject_cooling_center(request, center_id):
    center = get_object_or_404(
        CoolingCenter, 
        pk = center_id, 
        approval_status="pending",
        is_archived=False
    )
    center.approval_status = "rejected"
    center.save(update_fields=["approval_status"])
    return redirect("cooling_points:pending_cooling_centers")