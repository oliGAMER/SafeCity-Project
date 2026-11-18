from django.shortcuts import render

from cooling_points.models import CoolingCenter


def home(request):
    context = {}
    if request.user.is_authenticated and request.user.role == "volunteer":
        # US-2.2: volunteers see admin decisions on their own and their organization's centers.
        context["recent_decisions"] = CoolingCenter.objects.recent_decisions_for(request.user)
    return render(request, "core/home.html", context)
