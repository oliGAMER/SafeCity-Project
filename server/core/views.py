from django.shortcuts import render

from cooling_points.models import CoolingCenter
from incidents.my_reports import open_reports_by, sent_from_this_browser


def home(request):
    context = {}
    user = request.user
    if user.is_authenticated and user.role == "volunteer":
        # US-2.2: volunteers see admin decisions on their own and their organization's centers.
        context["recent_decisions"] = CoolingCenter.objects.recent_decisions_for(user)
    elif user.is_authenticated and user.role == "worker":
        # A worker who reported an emergency can get back to its status from Home.
        context["open_reports"] = list(open_reports_by(user))
    elif not user.is_authenticated:
        # A bystander has no account, so this browser remembers the reports it sent.
        context["browser_reports"] = sent_from_this_browser(request)
    return render(request, "core/home.html", context)
