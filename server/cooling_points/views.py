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
            center.organization = request.user.organization  # None if they have none
            center.approval_status = "pending"
            center.status = "closed"
            center.current_occupancy = 0
            center.is_archived = False

            center.save()

            messages.success(
                request,
                "Cooling center submitted for approval."
            )

            return redirect("cooling_points:my_cooling_centers")

    else:
        form = CoolingCenterRegistrationForm()

    return render(
        request,
        "cooling_points/register.html",
        {"form": form}
    )

def review_reason(request):
    """The admin's reason from the pending queue (optional to approve, required to reject)."""
    return request.POST.get("reason", "").strip()[:500]


@role_required("admin")
def pending_cooling_centers(request):
    pending_centers = CoolingCenter.objects.filter(
        approval_status="pending",
        is_archived=False
    ).select_related("manager__organization", "organization").order_by("id")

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
    center.record_decision("approved", review_reason(request))
    messages.success(request, f"{center.name} approved.")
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
    reason = review_reason(request)
    if not reason:
        messages.error(request, f"Give a reason for rejecting {center.name}. The organization will see it.")
        return redirect("cooling_points:pending_cooling_centers")
    center.record_decision("rejected", reason)
    messages.success(request, f"{center.name} rejected.")
    return redirect("cooling_points:pending_cooling_centers")

@role_required("volunteer")
def my_cooling_centers(request):
    my_centers = CoolingCenter.objects.filter(
        manager = request.user,
        is_archived = False
    ).order_by("id")

    context = {
        "my_centers":my_centers
    }

    return render(
        request, 
        "cooling_points/my_centers.html",
        context
    ) 


@role_required("volunteer")
def edit_cooling_center(request,center_id):
    center = get_object_or_404(
        CoolingCenter,
        pk=center_id,
        manager=request.user, 
        is_archived=False
    )

    if request.method == "POST":
        form = CoolingCenterRegistrationForm(request.POST, instance=center)
        if form.is_valid():
            form.save()
            messages.success(request, "Changes saved.")
            return redirect("cooling_points:my_cooling_centers")
    else:
        form = CoolingCenterRegistrationForm(instance=center)
    return render(request , "cooling_points/edit_center.html",  {"form": form, "center": center})


@role_required("volunteer")
@require_POST
def archive_cooling_center(request,center_id):
    center = get_object_or_404(
        CoolingCenter, 
        pk = center_id,
        manager=request.user,
        is_archived=False
    )
    center.is_archived = True
    center.save(update_fields=["is_archived"])
    messages.success(request, f"{center.name} archived.")
    return redirect("cooling_points:my_cooling_centers")
