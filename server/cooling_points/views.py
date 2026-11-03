from django.shortcuts import render, redirect
from django.contrib import messages
from core.decorators import role_required
from .forms import CoolingCenterRegistrationForm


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