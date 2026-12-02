"""US-4.5: the accepting center marks a report resolved / safe, with its outcome."""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from risk_zones.models import RiskZone, SeverityChange

from .models import DispatchPing, IncidentReport
from .test_accept import PIN, REQUESTS_DATA_URL, DispatchTestBase

User = get_user_model()


class ResolveTestBase(DispatchTestBase):
    """Edhi Point accepted the report (sending a team) two minutes after it was sent."""

    def setUp(self):
        super().setUp()
        sent = timezone.now() - timedelta(minutes=20)
        IncidentReport.objects.filter(pk=self.report.pk).update(created_at=sent)
        with mock.patch("django.utils.timezone.now", return_value=sent + timedelta(minutes=2)):
            self.accept("Edhi Point", "dispatch")
        self.report.refresh_from_db()

    def resolve(self, center_name="Edhi Point", outcome="recovered"):
        data = {} if outcome is None else {"outcome": outcome}
        return self.answer("resolve", center_name, **data)


class ResolveRecordsTheOutcomeTests(ResolveTestBase):
    """Card item 1: resolving records the response time and the outcome on the report."""

    def test_the_accepted_request_offers_resolve_with_the_outcomes(self):
        response = self.requests_page("Edhi Point")
        self.assertContains(response, reverse("incidents:resolve_request", args=[self.ping("Edhi Point").pk]))
        self.assertContains(response, 'name="outcome"')
        for value, label in IncidentReport.Outcome.choices:
            self.assertContains(response, f'<option value="{value}">{label}</option>', html=True)
        self.assertContains(response, "Mark resolved / safe")

    def test_resolving_records_the_outcome_the_time_and_the_response_time(self):
        before = timezone.now()
        response = self.resolve(outcome="hospital")
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, IncidentReport.Status.RESOLVED)
        self.assertEqual(self.report.outcome, IncidentReport.Outcome.HOSPITAL)
        self.assertTrue(before <= self.report.resolved_at <= timezone.now())
        # Response time as the ERD defines it: the accepting ping's answer minus when the report was sent.
        self.assertEqual(self.report.response_time, timedelta(minutes=2))
        self.assertEqual(self.report.response_time_label, "2 min")
        self.assertContains(response, f"Report #{self.report.pk} resolved: Taken to hospital.")

    def test_an_outcome_is_required(self):
        for outcome in (None, "", "teleported"):
            with self.subTest(outcome=outcome):
                response = self.resolve(outcome=outcome)
                self.assertContains(response, f"Choose the outcome for report #{self.report.pk}.")
                self.report.refresh_from_db()
                self.assertEqual(self.report.status, IncidentReport.Status.ACCEPTED)

    def test_only_the_accepting_center_can_resolve(self):
        response = self.resolve(center_name="Gulshan")
        self.assertContains(response, f"Only the center that accepted report #{self.report.pk} can resolve it.")
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, IncidentReport.Status.ACCEPTED)
        # And never another volunteer's request.
        self.client.force_login(self.volunteers["Gulshan"])
        url = reverse("incidents:resolve_request", args=[self.ping("Edhi Point").pk])
        self.assertEqual(self.client.post(url, {"outcome": "recovered"}).status_code, 404)

    def test_a_report_is_resolved_only_once(self):
        self.resolve(outcome="recovered")
        response = self.resolve(outcome="not_found")
        self.assertContains(response, f"Report #{self.report.pk} is already resolved.")
        self.report.refresh_from_db()
        self.assertEqual(self.report.outcome, IncidentReport.Outcome.RECOVERED)

    def test_a_report_nobody_accepted_cannot_be_resolved(self):
        other = IncidentReport.objects.create(latitude=PIN[0], longitude=PIN[1], victim_status="conscious")
        ping = DispatchPing.objects.create(incident=other, center=self.centers["Edhi Point"], distance_km=1)
        self.client.force_login(self.volunteers["Edhi Point"])
        self.client.post(reverse("incidents:resolve_request", args=[ping.pk]), {"outcome": "recovered"})
        other.refresh_from_db()
        self.assertEqual(other.status, IncidentReport.Status.OPEN)

    def test_the_report_is_locked_while_it_is_resolved(self):
        with mock.patch.object(
            IncidentReport.objects, "select_for_update", wraps=IncidentReport.objects.select_for_update,
        ) as lock:
            self.resolve()
        lock.assert_called_once_with()

    def test_must_be_posted_by_a_volunteer(self):
        url = reverse("incidents:resolve_request", args=[self.ping("Edhi Point").pk])
        self.client.force_login(self.volunteers["Edhi Point"])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.force_login(self.worker)
        self.assertEqual(self.client.post(url, {"outcome": "recovered"}).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.post(url, {"outcome": "recovered"}).status_code, 302)  # to log in
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, IncidentReport.Status.ACCEPTED)


class ResolvedLeavesTheListTests(ResolveTestBase):
    """Card item 2: resolved reports leave the active list and stay available in the incident record."""

    def test_it_leaves_the_requests_page_of_every_center(self):
        self.resolve()
        for name in ("Edhi Point", "Gulshan"):
            with self.subTest(center=name):
                response = self.requests_page(name)
                self.assertNotContains(response, f"Report #{self.report.pk}")
                self.assertContains(response, "No emergency requests right now")
                self.assertEqual(self.client.get(REQUESTS_DATA_URL).json(), {"pings": [], "waiting": 0})

    def test_the_record_is_kept_with_its_outcome_and_pings(self):
        self.resolve(outcome="handed_over")
        report = IncidentReport.objects.get(pk=self.report.pk)
        self.assertEqual(report.accepted_center, self.centers["Edhi Point"])
        self.assertEqual(report.pings.count(), 3)
        self.client.force_login(User.objects.create_superuser(username="resolve_admin", password="TestPass123!"))
        listing = self.client.get(reverse("admin:incidents_incidentreport_changelist"))
        self.assertContains(listing, "Handed over to Rescue 1122 or Edhi")
        self.assertContains(listing, "2 min")
        detail = self.client.get(reverse("admin:incidents_incidentreport_change", args=[report.pk]))
        self.assertContains(detail, "Response time")
        self.assertEqual(
            self.client.get(reverse("admin:incidents_incidentreport_delete", args=[report.pk])).status_code, 403,
        )

    def test_the_reporter_sees_it_resolved_and_the_page_stops_checking(self):
        self.resolve(outcome="recovered")
        response = self.status_page()
        self.assertContains(response, "Resolved: Safe: recovered on site.")
        self.assertContains(response, "Edhi Point closed this report")
        self.assertContains(response, "data-final")
        self.assertNotContains(response, "this page updates every 10 seconds")
        self.assertNotContains(response, "While you wait")


class KeptAsDataTests(ResolveTestBase):
    """Card item 3: stored outcomes and severity logs are kept as data for a future model."""

    def test_outcomes_are_stored_as_fixed_categories(self):
        self.resolve(outcome="not_found")
        self.assertEqual(IncidentReport.objects.values_list("outcome", flat=True).get(pk=self.report.pk), "not_found")
        self.assertEqual(
            IncidentReport.Outcome.values, ["recovered", "hospital", "handed_over", "not_found"],
        )

    def test_the_report_keeps_its_zone_and_the_zone_keeps_its_severity_log(self):
        zone = RiskZone.objects.create(
            name="Saddar", center_latitude=PIN[0], center_longitude=PIN[1], radius_meters=2000,
            current_severity="warning",
        )
        SeverityChange.objects.create(zone=zone, old_severity="watch", new_severity="warning")
        IncidentReport.objects.filter(pk=self.report.pk).update(risk_zone=zone)
        self.resolve()
        self.report.refresh_from_db()
        self.assertEqual(self.report.risk_zone, zone)
        self.client.force_login(User.objects.create_superuser(username="data_admin", password="TestPass123!"))
        change = SeverityChange.objects.get(zone=zone)
        delete_url = reverse("admin:risk_zones_severitychange_delete", args=[change.pk])
        self.assertEqual(self.client.get(delete_url).status_code, 403)
        self.assertEqual(SeverityChange.objects.filter(zone=zone).count(), 1)
