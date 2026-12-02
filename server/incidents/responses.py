"""How a cooling center answers a ping (US-4.3): accept it with a response type, or decline it."""
from django.db import transaction
from django.utils import timezone

from .models import DispatchPing, IncidentReport


class PingNotWaiting(Exception):
    """The ping can't be answered any more: another center took the report, or it was already answered."""


def _lock_for_answer(ping):
    """Lock the ping's report, then read the ping again. Call inside a transaction.

    Every answer locks the report first, so two centers answering at the same moment take
    turns: the second one sees the first one's answer. Locking in the same order every
    time also means two answers can't deadlock.
    """
    incident = IncidentReport.objects.select_for_update().get(pk=ping.incident_id)
    ping = DispatchPing.objects.select_related("center").get(pk=ping.pk)
    if incident.status != IncidentReport.Status.OPEN or ping.response != DispatchPing.Response.PENDING:
        raise PingNotWaiting
    return incident, ping


def accept_ping(ping, response_type):
    """The first center to accept gets the report; every other waiting ping is marked as taken.

    Records the center, its choice (send a team, or receive the person on site) and the
    time (the ping's responded_at). Raises PingNotWaiting if the report was already taken.
    """
    with transaction.atomic():
        incident, ping = _lock_for_answer(ping)
        ping.response = DispatchPing.Response.ACCEPTED
        ping.responded_at = timezone.now()
        ping.save(update_fields=["response", "responded_at"])

        incident.status = IncidentReport.Status.ACCEPTED
        incident.accepted_center = ping.center
        incident.response_type = response_type
        incident.save(update_fields=["status", "accepted_center", "response_type"])

        incident.pings.filter(response=DispatchPing.Response.PENDING).update(
            response=DispatchPing.Response.EXPIRED
        )
    return incident


def decline_ping(ping):
    """Mark the ping declined. The report stays open for the other centers."""
    with transaction.atomic():
        _, ping = _lock_for_answer(ping)
        ping.response = DispatchPing.Response.DECLINED
        ping.responded_at = timezone.now()
        ping.save(update_fields=["response", "responded_at"])
    return ping
