"""Let reporters find their reports again after they leave the status page.

Signed-in reporters see every report they sent on My reports, and a worker's Home shows
the ones still open. A bystander without an account has no list, so the browser session
remembers the last few reports it sent and the public Home page links back to them.
Only that browser sees them; the status pages stay behind their random public_id.
"""
from .models import IncidentReport

SESSION_KEY = "sent_reports"
REMEMBERED = 5
STILL_OPEN = [IncidentReport.Status.OPEN, IncidentReport.Status.ACCEPTED]


def remember(request, report):
    """Note a report sent from this browser: newest first, keeping the last few."""
    code = str(report.public_id)
    earlier = [c for c in request.session.get(SESSION_KEY, []) if c != code]
    request.session[SESSION_KEY] = [code] + earlier[: REMEMBERED - 1]


def _visible(reports):
    # Archived reports were closed or mistaken; they leave every list (US-4.8).
    return reports.exclude(status=IncidentReport.Status.ARCHIVED).select_related("accepted_center")


def reports_by(user):
    """Every report the user sent while signed in, newest first."""
    return _visible(IncidentReport.objects.filter(reporter=user))


def open_reports_by(user):
    """The user's reports that are still waiting for a center or being answered."""
    return reports_by(user).filter(status__in=STILL_OPEN)


def sent_from_this_browser(request):
    """The reports this browser remembers sending, newest first."""
    codes = request.session.get(SESSION_KEY, [])
    if not codes:
        return []
    return list(_visible(IncidentReport.objects.filter(public_id__in=codes)))
