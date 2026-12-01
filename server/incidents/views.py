import logging

from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache

from core.decorators import role_required

from .dispatch import route_incident
from .forms import IncidentReportForm
from .models import DispatchPing, IncidentReport, zone_for_point
from .spam import give_back_slot, take_report_slot

logger = logging.getLogger(__name__)


def report_emergency(request):
    """Report a heat emergency (US-4.1). No account needed, so bystanders can report too."""
    if request.method == "POST":
        anonymous = not request.user.is_authenticated
        # Spam protection: count first, so a burst of reports can't all slip past the check.
        if anonymous and not take_report_slot(request):
            return render(request, "incidents/report_limited.html", status=429)
        form = IncidentReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            if request.user.is_authenticated:
                report.reporter = request.user
            report.risk_zone = zone_for_point(report.latitude, report.longitude)
            report.save()
            # US-4.2: ping the nearest available centers. The report is already saved, so if
            # routing fails the reporter still gets the confirmation and the "call 1122" message.
            try:
                with transaction.atomic():
                    route_incident(report)
            except Exception:
                logger.exception("Routing failed for incident report %s", report.pk)
            return redirect("incidents:report_received", public_id=report.public_id)
        if anonymous:
            give_back_slot(request)  # Mistakes on the form don't use up the limit.
    else:
        form = IncidentReportForm()
    return render(request, "incidents/report.html", {"form": form})


def report_received(request, public_id):
    """The reporter's confirmation, with the report number (US-4.1).

    The address uses the random public_id, so only the reporter (or anyone they share
    the link with) can open it. Report numbers can't be guessed to see other reports.
    """
    report = get_object_or_404(IncidentReport, public_id=public_id)
    pings = report.pings.select_related("center")
    return render(request, "incidents/report_received.html", {"report": report, "pings": pings})


@role_required("volunteer")
def emergency_requests(request):
    """Pending pings for the volunteer's own centers, newest first (US-4.2).

    Only the centers that were pinged see the exact location (privacy NFR).
    Accepting or declining comes in US-4.3.
    """
    pings = pending_pings_for(request.user).select_related("incident", "center")
    return render(request, "incidents/emergency_requests.html", {"pings": pings})


@never_cache
@role_required("volunteer")
def emergency_requests_data(request):
    """The pending ping ids as JSON, so the page reloads itself when a new one arrives."""
    return JsonResponse({"pings": list(pending_pings_for(request.user).values_list("id", flat=True))})


def pending_pings_for(volunteer):
    """Newest emergency first; within one emergency, the volunteer's nearest center first."""
    return DispatchPing.objects.filter(
        center__manager=volunteer, response=DispatchPing.Response.PENDING,
    ).order_by("-incident__created_at", "distance_km", "id")  # id: same order every time, even on ties
