import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from core.decorators import role_required

from .dispatch import route_incident
from .forms import IncidentReportForm
from .models import DispatchPing, IncidentReport, zone_for_point
from .my_reports import remember, reports_by
from .responses import NotResolvable, PingNotWaiting, accept_ping, decline_ping, resolve_incident
from .spam import give_back_slot, take_report_slot
from . import translations

logger = logging.getLogger(__name__)


def _in_language(request, template_name, context, status=200):
    """Render a report screen in English or Urdu (Trello: Urdu / English toggle).

    The language comes from "?lang=" or the sc-lang cookie. Choosing one with "?lang="
    sets the cookie, so it carries over to the next page (e.g. after Send report).
    """
    lang = translations.language(request)
    lang_text = translations.texts(lang)
    context = {**context, "page_lang": lang, "page_dir": lang_text["dir"], "lang_text": lang_text}
    response = render(request, template_name, context, status=status)
    if request.GET.get("lang") in translations.LANGUAGES:
        translations.remember(response, lang, secure=request.is_secure())
    return response


def report_emergency(request):
    """Report a heat emergency (US-4.1). No account needed, so bystanders can report too."""
    lang = translations.language(request)
    if request.method == "POST":
        anonymous = not request.user.is_authenticated
        # Spam protection: count first, so a burst of reports can't all slip past the check.
        if anonymous and not take_report_slot(request):
            return _in_language(request, "incidents/report_limited.html", {}, status=429)
        form = IncidentReportForm(request.POST, lang=lang)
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
            if anonymous:
                # No account to list it under, so this browser keeps a link back (Home page).
                remember(request, report)
            return redirect("incidents:report_received", public_id=report.public_id)
        if anonymous:
            give_back_slot(request)  # Mistakes on the form don't use up the limit.
    else:
        form = IncidentReportForm(lang=lang)
    return _in_language(request, "incidents/report.html", {"form": form})


def report_received(request, public_id):
    """The reporter's status page: the report number, then live progress (US-4.1, US-4.3).

    The address uses the random public_id, so only the reporter (or anyone they share
    the link with) can open it. Report numbers can't be guessed to see other reports.
    The page asks report_status_data every 10 seconds and reloads when something changed,
    e.g. a center accepted, so the reporter sees it within 15 seconds.
    """
    report = get_object_or_404(IncidentReport.objects.select_related("accepted_center"), public_id=public_id)
    pings = list(report.pings.select_related("center"))
    return _in_language(request, "incidents/report_received.html", {
        "report": report,
        "pings": pings,
        "waiting": any(ping.response == DispatchPing.Response.PENDING for ping in pings),
        "state": report_state(report),
    })


MY_REPORTS_SHOWN = 50  # a worker sends a handful at most; this only caps a runaway list


@login_required
def my_reports(request):
    """The signed-in user's reports, newest first, each linking to its live status page."""
    return render(request, "incidents/my_reports.html", {"reports": reports_by(request.user)[:MY_REPORTS_SHOWN]})


@require_POST
def try_again(request, public_id):
    """Wireframe 07b "Try again": ask more centers about the same report when none is left to answer.

    Decided on #30. Only for an open report with no request still waiting; centers already
    asked are skipped, and no second report is made. The report is locked, so a double tap
    asks each center only once.
    """
    report = get_object_or_404(IncidentReport, public_id=public_id)
    say = translations.texts(translations.language(request))
    try:
        with transaction.atomic():
            report = IncidentReport.objects.select_for_update().get(pk=report.pk)
            if report.status == IncidentReport.Status.ACCEPTED:
                messages.info(request, say["msg_already_accepted"])
                return redirect("incidents:report_received", public_id=report.public_id)
            if report.status != IncidentReport.Status.OPEN:
                messages.info(request, say["msg_closed"])
                return redirect("incidents:report_received", public_id=report.public_id)
            if report.pings.filter(response=DispatchPing.Response.PENDING).exists():
                messages.info(request, say["msg_still_waiting"])
                return redirect("incidents:report_received", public_id=report.public_id)
            pings = route_incident(report)
    except Exception:
        logger.exception("Trying again failed for incident report %s", report.pk)
        pings = []
    if pings:
        if len(pings) == 1:
            messages.success(request, say["msg_sent_one_more"])
        else:
            messages.success(request, say["msg_sent_more"].format(count=len(pings)))
    else:
        messages.error(request, say["msg_still_none"])
    return redirect("incidents:report_received", public_id=report.public_id)


@never_cache
def report_status_data(request, public_id):
    """A short code that changes whenever the reporter's status page would change (JSON)."""
    report = get_object_or_404(IncidentReport, public_id=public_id)
    return JsonResponse({"state": report_state(report)})


def report_state(report):
    """Changes whenever the report's status changes or one of its pings is answered."""
    answers = report.pings.order_by("id").values_list("id", "response")
    return report.status + "|" + ",".join(f"{pk}:{answer}" for pk, answer in answers)


@role_required("volunteer")
def emergency_requests(request):
    """The requests sent to the volunteer's own centers whose report is still active (US-4.2, US-4.3).

    Waiting requests can be accepted or declined. Accepted ones stay until they are resolved.
    Requests another center took, or that the volunteer declined, stay listed (without the
    location) until the report closes. Only the centers that were pinged see the exact
    location (privacy NFR), and only while the request is theirs to answer or handle.
    """
    pings = active_pings_for(request.user).select_related("incident", "center")
    return render(request, "incidents/emergency_requests.html", {
        "pings": pings,
        "outcomes": IncidentReport.Outcome.choices,
    })


@never_cache
@role_required("volunteer")
def emergency_requests_data(request):
    """What the requests page shows, as JSON, so the page reloads itself when it changes.

    `pings` is one "id:answer" entry per listed request; `waiting` is how many still need an answer.
    """
    return JsonResponse({
        "pings": ping_states(active_pings_for(request.user)),
        "waiting": pending_pings_for(request.user).count(),
    })


@role_required("volunteer")
@require_POST
def accept_request(request, ping_id):
    """Accept a request with a choice: send a team, or receive the person at the center (US-4.3).

    The first center to accept gets the report; the other centers see it as taken.
    """
    ping = get_object_or_404(DispatchPing, pk=ping_id, center__manager=request.user)
    response_type = request.POST.get("response_type")
    if response_type not in IncidentReport.ResponseType.values:
        messages.error(request, "Choose how you will help: send a team, or receive the person at your center.")
        return redirect("incidents:emergency_requests")
    try:
        incident = accept_ping(ping, response_type)
    except PingNotWaiting:
        messages.warning(request, not_waiting_message(ping))
    else:
        if response_type == IncidentReport.ResponseType.DISPATCH:
            next_step = "send a team to the location."
        else:
            next_step = f"the reporter was asked to bring the person to {incident.accepted_center.name}."
        messages.success(request, f"You accepted report #{incident.pk}: {next_step} The reporter can see that help is coming.")
    return redirect("incidents:emergency_requests")


@role_required("volunteer")
@require_POST
def decline_request(request, ping_id):
    """Decline a request (US-4.3). It is marked declined; the other centers can still accept it."""
    ping = get_object_or_404(DispatchPing, pk=ping_id, center__manager=request.user)
    try:
        decline_ping(ping)
    except PingNotWaiting:
        messages.warning(request, not_waiting_message(ping))
    else:
        messages.info(request, f"You declined report #{ping.incident_id}.")
    return redirect("incidents:emergency_requests")


@role_required("volunteer")
@require_POST
def resolve_request(request, ping_id):
    """Mark an accepted report resolved / safe with its outcome (US-4.5).

    Only the volunteer of the center that accepted it can. The report then leaves the
    requests page; the record (outcome, times, pings) is kept.
    """
    ping = get_object_or_404(DispatchPing, pk=ping_id, center__manager=request.user)
    outcome = request.POST.get("outcome")
    if outcome not in IncidentReport.Outcome.values:
        messages.error(request, f"Choose the outcome for report #{ping.incident_id}.")
        return redirect("incidents:emergency_requests")
    try:
        incident = resolve_incident(ping, outcome)
    except NotResolvable:
        incident = IncidentReport.objects.get(pk=ping.incident_id)
        if incident.status == IncidentReport.Status.RESOLVED:
            messages.info(request, f"Report #{incident.pk} is already resolved.")
        else:
            messages.warning(request, f"Only the center that accepted report #{incident.pk} can resolve it.")
    else:
        messages.success(
            request,
            f"Report #{incident.pk} resolved: {incident.get_outcome_display()}. "
            "It has left your list, and the record is kept.",
        )
    return redirect("incidents:emergency_requests")


INCIDENTS_PER_PAGE = 50


@role_required("admin")
def incident_list(request):
    """Every emergency report for admins, newest first (wireframe 15, US-4.8).

    Archived reports are hidden unless "Archived" is chosen; they are never deleted.
    """
    show_archived = request.GET.get("show") == "archived"
    reports = IncidentReport.objects.select_related("risk_zone", "accepted_center")
    if show_archived:
        reports = reports.filter(status=IncidentReport.Status.ARCHIVED)
    else:
        reports = reports.exclude(status=IncidentReport.Status.ARCHIVED)
    page_obj = Paginator(reports, INCIDENTS_PER_PAGE).get_page(request.GET.get("page"))
    return render(request, "incidents/incident_list.html", {"page_obj": page_obj, "show_archived": show_archived})


@role_required("admin")
@require_POST
def archive_incident(request, report_id):
    """Archive a resolved or mistaken report (US-4.8): status archived, the row is kept.

    It leaves the incident list and the volunteers' requests pages; nobody can accept or
    resolve it any more. The report is locked, so it can't be archived while a center is
    answering at the same moment.
    """
    with transaction.atomic():
        report = get_object_or_404(IncidentReport.objects.select_for_update(), pk=report_id)
        if report.status == IncidentReport.Status.ARCHIVED:
            messages.info(request, f"Report #{report.pk} is already archived.")
        else:
            report.status = IncidentReport.Status.ARCHIVED
            report.save(update_fields=["status"])
            messages.success(request, f"Report #{report.pk} archived. It's hidden from the lists and kept on record.")
    return redirect("incidents:incident_list")


def not_waiting_message(ping):
    """Why a request can no longer be answered."""
    ping.refresh_from_db()
    incident = IncidentReport.objects.get(pk=ping.incident_id)
    if incident.accepted_center_id and incident.accepted_center_id != ping.center_id:
        return f"Another center already accepted report #{incident.pk}."
    return f"Report #{incident.pk} is no longer waiting for an answer."


def active_pings_for(volunteer):
    """Requests to the volunteer's centers whose report is still open or accepted.

    Newest emergency first; within one emergency, the volunteer's nearest center first.
    """
    return DispatchPing.objects.filter(
        center__manager=volunteer,
        incident__status__in=[IncidentReport.Status.OPEN, IncidentReport.Status.ACCEPTED],
    ).order_by("-incident__created_at", "distance_km", "id")  # id: same order every time, even on ties


def pending_pings_for(volunteer):
    """Requests to the volunteer's centers that still need an answer."""
    return active_pings_for(volunteer).filter(
        response=DispatchPing.Response.PENDING, incident__status=IncidentReport.Status.OPEN,
    )


def ping_states(pings):
    """One "id:answer" entry per request, in page order. The page reloads when this changes."""
    return [f"{pk}:{answer}" for pk, answer in pings.values_list("id", "response")]
