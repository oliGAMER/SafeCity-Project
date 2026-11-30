from django.shortcuts import get_object_or_404, redirect, render

from .forms import IncidentReportForm
from .models import IncidentReport, zone_for_point


def report_emergency(request):
    """Report a heat emergency (US-4.1). No account needed, so bystanders can report too."""
    if request.method == "POST":
        form = IncidentReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            if request.user.is_authenticated:
                report.reporter = request.user
            report.risk_zone = zone_for_point(report.latitude, report.longitude)
            report.save()
            # US-4.2 hook: route the report to the nearest available centers here.
            return redirect("incidents:report_received", public_id=report.public_id)
    else:
        form = IncidentReportForm()
    return render(request, "incidents/report.html", {"form": form})


def report_received(request, public_id):
    """The reporter's confirmation, with the report number (US-4.1).

    The address uses the random public_id, so only the reporter (or anyone they share
    the link with) can open it. Report numbers can't be guessed to see other reports.
    """
    report = get_object_or_404(IncidentReport, public_id=public_id)
    return render(request, "incidents/report_received.html", {"report": report})
