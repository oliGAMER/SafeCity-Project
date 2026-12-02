"""US-4.3: a center volunteer accepts a request (sending a team or receiving the person) or declines it."""
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from cooling_points.models import CoolingCenter
from core.test_utils import confirm_button

from .dispatch import route_incident
from .models import DispatchPing, IncidentReport

User = get_user_model()
REQUESTS_URL = reverse("incidents:emergency_requests")
REQUESTS_DATA_URL = reverse("incidents:emergency_requests_data")
PIN = ("24.852921", "67.020605")


class DispatchTestBase(TestCase):
    """One report, routed to three centers about 1, 2 and 3 km away, each run by its own volunteer."""

    @classmethod
    def setUpTestData(cls):
        cls.worker = User.objects.create_user(username="dispatch_worker", password="TestPass123!", role="worker")
        cls.centers = {}
        cls.volunteers = {}
        for name, latitude in (("Edhi Point", "24.860000"), ("Gulshan", "24.870000"), ("Korangi", "24.880000")):
            volunteer = User.objects.create_user(
                username=f"vol_{name.split()[0].lower()}", password="TestPass123!", role="volunteer",
            )
            cls.volunteers[name] = volunteer
            cls.centers[name] = CoolingCenter.objects.create(
                name=name, manager=volunteer, address=f"{name} Road, Karachi", capacity=30,
                latitude=latitude, longitude="67.030000", approval_status="approved", status="open",
            )

    def setUp(self):
        self.report = IncidentReport.objects.create(
            latitude=Decimal(PIN[0]), longitude=Decimal(PIN[1]),
            victim_status="unconscious", note="Collapsed at the bus stop",
        )
        route_incident(self.report)

    def ping(self, center_name):
        return self.report.pings.get(center=self.centers[center_name])

    def answer(self, action, center_name, **data):
        self.client.force_login(self.volunteers[center_name])
        url = reverse(f"incidents:{action}_request", args=[self.ping(center_name).pk])
        return self.client.post(url, data, follow=True)

    def accept(self, center_name, response_type="dispatch"):
        return self.answer("accept", center_name, response_type=response_type)

    def decline(self, center_name):
        return self.answer("decline", center_name)

    def requests_page(self, center_name):
        self.client.force_login(self.volunteers[center_name])
        return self.client.get(REQUESTS_URL)

    def status_page(self):
        self.client.logout()
        return self.client.get(reverse("incidents:report_received", args=[self.report.public_id]))

    def status_data(self):
        return self.client.get(reverse("incidents:report_status_data", args=[self.report.public_id]))


class AcceptWithAChoiceTests(DispatchTestBase):
    """Card item 1: accepting shows the choice and records the center and time."""

    def test_a_waiting_request_offers_both_choices_and_decline(self):
        response = self.requests_page("Edhi Point")
        ping = self.ping("Edhi Point")
        self.assertContains(response, reverse("incidents:accept_request", args=[ping.pk]))
        self.assertContains(response, 'name="response_type" value="dispatch"')
        self.assertContains(response, 'name="response_type" value="on_site"')
        self.assertContains(response, "Send a team to the location")
        self.assertContains(response, "Receive the person at Edhi Point")
        self.assertContains(response, reverse("incidents:decline_request", args=[ping.pk]))

    def test_accepting_records_the_center_the_choice_and_the_time(self):
        before = timezone.now()
        response = self.accept("Edhi Point", "on_site")
        after = timezone.now()
        self.report.refresh_from_db()
        ping = self.ping("Edhi Point")
        self.assertEqual(self.report.status, IncidentReport.Status.ACCEPTED)
        self.assertEqual(self.report.accepted_center, self.centers["Edhi Point"])
        self.assertEqual(self.report.response_type, IncidentReport.ResponseType.ON_SITE)
        self.assertEqual(ping.response, DispatchPing.Response.ACCEPTED)
        self.assertTrue(before <= ping.responded_at <= after)
        self.assertContains(response, f"You accepted report #{self.report.pk}")

    def test_the_accepted_request_shows_the_choice(self):
        self.accept("Edhi Point", "dispatch")
        response = self.requests_page("Edhi Point")
        self.assertContains(response, "You accepted:</strong> Team sent to the location")
        self.assertContains(response, PIN[0])  # still theirs to handle, so the location stays
        self.assertNotContains(response, reverse("incidents:accept_request", args=[self.ping("Edhi Point").pk]))

    def test_a_choice_is_required(self):
        for data in ({}, {"response_type": "teleport"}):
            with self.subTest(data=data):
                response = self.answer("accept", "Edhi Point", **data)
                self.assertContains(response, "Choose how you will help")
                self.report.refresh_from_db()
                self.assertEqual(self.report.status, IncidentReport.Status.OPEN)
                self.assertEqual(self.ping("Edhi Point").response, DispatchPing.Response.PENDING)

    def test_answers_must_be_posted(self):
        self.client.force_login(self.volunteers["Edhi Point"])
        for action in ("accept", "decline"):
            url = reverse(f"incidents:{action}_request", args=[self.ping("Edhi Point").pk])
            self.assertEqual(self.client.get(url).status_code, 405)

    def test_a_volunteer_can_only_answer_their_own_centers_requests(self):
        self.client.force_login(self.volunteers["Gulshan"])
        url = reverse("incidents:accept_request", args=[self.ping("Edhi Point").pk])
        self.assertEqual(self.client.post(url, {"response_type": "dispatch"}).status_code, 404)
        self.assertEqual(self.ping("Edhi Point").response, DispatchPing.Response.PENDING)

    def test_workers_get_403_and_guests_must_log_in(self):
        url = reverse("incidents:accept_request", args=[self.ping("Edhi Point").pk])
        response = self.client.post(url, {"response_type": "dispatch"})
        self.assertRedirects(response, f'{reverse("accounts:login")}?next={url}', fetch_redirect_response=False)
        self.client.force_login(self.worker)
        self.assertEqual(self.client.post(url, {"response_type": "dispatch"}).status_code, 403)
        self.assertEqual(self.ping("Edhi Point").response, DispatchPing.Response.PENDING)

    def test_the_accepting_center_shows_in_django_admin(self):
        self.accept("Edhi Point")
        self.client.force_login(User.objects.create_superuser(username="accept_admin", password="TestPass123!"))
        response = self.client.get(reverse("admin:incidents_incidentreport_changelist"))
        self.assertContains(response, "Edhi Point")


class FirstAcceptanceWinsTests(DispatchTestBase):
    """Card item 2: the first acceptance locks the report; other centers see it as taken."""

    def test_the_other_requests_are_marked_taken(self):
        self.accept("Edhi Point")
        self.assertEqual(self.ping("Gulshan").response, DispatchPing.Response.EXPIRED)
        self.assertEqual(self.ping("Korangi").response, DispatchPing.Response.EXPIRED)

    def test_a_second_center_cannot_accept_a_taken_report(self):
        self.accept("Edhi Point", "dispatch")
        response = self.accept("Gulshan", "on_site")
        self.assertContains(response, f"Another center already accepted report #{self.report.pk}.")
        self.report.refresh_from_db()
        self.assertEqual(self.report.accepted_center, self.centers["Edhi Point"])
        self.assertEqual(self.report.response_type, IncidentReport.ResponseType.DISPATCH)
        self.assertEqual(self.ping("Gulshan").response, DispatchPing.Response.EXPIRED)

    def test_other_centers_see_it_as_taken_without_the_location(self):
        self.accept("Edhi Point")
        response = self.requests_page("Gulshan")
        self.assertContains(response, f"Report #{self.report.pk}")
        self.assertContains(response, "Another center accepted this request.")
        self.assertNotContains(response, PIN[0])
        self.assertNotContains(response, reverse("incidents:accept_request", args=[self.ping("Gulshan").pk]))

    def test_the_report_is_locked_while_a_center_answers(self):
        with mock.patch.object(
            IncidentReport.objects, "select_for_update", wraps=IncidentReport.objects.select_for_update,
        ) as lock:
            self.accept("Edhi Point")
        lock.assert_called_once_with()

    def test_a_request_already_answered_in_another_tab_is_not_answered_again(self):
        self.decline("Edhi Point")
        response = self.accept("Edhi Point")
        self.assertContains(response, f"Report #{self.report.pk} is no longer waiting for an answer.")
        self.assertEqual(self.ping("Edhi Point").response, DispatchPing.Response.DECLINED)
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, IncidentReport.Status.OPEN)

    def test_the_requests_page_notices_when_a_request_is_taken(self):
        gulshan = self.ping("Gulshan")
        self.client.force_login(self.volunteers["Gulshan"])
        before = self.client.get(REQUESTS_DATA_URL).json()
        self.assertEqual(before, {"pings": [f"{gulshan.pk}:pending"], "waiting": 1})
        self.accept("Edhi Point")
        self.client.force_login(self.volunteers["Gulshan"])
        after = self.client.get(REQUESTS_DATA_URL)
        self.assertEqual(after.json(), {"pings": [f"{gulshan.pk}:expired"], "waiting": 0})
        self.assertIn("no-store", after["Cache-Control"])


class ReporterSeesTheUpdateTests(DispatchTestBase):
    """Card item 3: the reporter's status page shows the update within 15 seconds (it checks every 10 s)."""

    def test_while_waiting_it_lists_the_centers_asked(self):
        response = self.status_page()
        self.assertContains(response, "Sent to the 3 nearest cooling centers")
        self.assertContains(response, "Waiting for a center to accept.")

    def test_after_a_team_is_sent_it_says_help_is_coming(self):
        self.accept("Edhi Point", "dispatch")
        response = self.status_page()
        self.assertContains(response, "Help is coming: Edhi Point accepted your report.")
        self.assertContains(response, "A team from Edhi Point is on the way to the location.")
        self.assertNotContains(response, "Waiting for a center to accept.")

    def test_for_receive_on_site_it_says_where_to_take_the_person(self):
        self.accept("Edhi Point", "on_site")
        response = self.status_page()
        self.assertContains(response, "Edhi Point will receive the person.")
        self.assertContains(response, "Edhi Point Road, Karachi")
        self.assertContains(response, "destination=24.860000,67.030000")

    def test_the_page_checks_for_updates_every_10_seconds(self):
        response = self.status_page()
        data_url = reverse("incidents:report_status_data", args=[self.report.public_id])
        self.assertContains(response, f'data-status-url="{data_url}"')
        self.assertContains(response, f'data-state="{self.status_data().json()["state"]}"')
        self.assertContains(response, "incidents/js/report_status.js")
        self.assertContains(response, "this page updates every 10 seconds")
        self.assertContains(response, 'id="status-connection"')

    def test_the_status_changes_when_a_center_answers(self):
        waiting = self.status_data().json()["state"]
        self.decline("Korangi")
        declined = self.status_data().json()["state"]
        self.accept("Edhi Point")
        accepted = self.status_data().json()["state"]
        self.assertEqual(len({waiting, declined, accepted}), 3)

    def test_the_status_data_holds_no_details_and_is_never_cached(self):
        self.client.logout()
        response = self.status_data()
        self.assertEqual(set(response.json()), {"state"})
        self.assertNotContains(response, PIN[0])
        self.assertIn("no-store", response["Cache-Control"])

    def test_an_unknown_report_has_no_status(self):
        url = reverse("incidents:report_status_data", args=["00000000-0000-0000-0000-000000000000"])
        self.assertEqual(self.client.get(url).status_code, 404)


class DeclineTests(DispatchTestBase):
    """Card item 4: a volunteer can decline a request; it is marked declined."""

    def test_declining_marks_the_request_declined(self):
        before = timezone.now()
        response = self.decline("Korangi")
        ping = self.ping("Korangi")
        self.assertEqual(ping.response, DispatchPing.Response.DECLINED)
        self.assertTrue(before <= ping.responded_at <= timezone.now())
        self.assertContains(response, f"You declined report #{self.report.pk}.")
        # The others can still accept it.
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, IncidentReport.Status.OPEN)
        self.assertEqual(self.ping("Edhi Point").response, DispatchPing.Response.PENDING)

    def test_decline_asks_first(self):
        response = self.requests_page("Korangi")
        button = confirm_button(response, f"Decline report #{self.report.pk}?")
        self.assertEqual(button["data-confirm-body"], "The other centers can still accept it.")
        self.assertEqual(button["data-confirm-ok"], "Decline request")

    def test_a_declined_request_shows_as_declined_without_the_location(self):
        self.decline("Korangi")
        response = self.requests_page("Korangi")
        self.assertContains(response, "You declined this request.")
        self.assertNotContains(response, PIN[0])
        self.client.force_login(self.volunteers["Korangi"])
        self.assertEqual(self.client.get(REQUESTS_DATA_URL).json()["waiting"], 0)

    def test_a_taken_report_cannot_be_declined(self):
        self.accept("Edhi Point")
        response = self.decline("Gulshan")
        self.assertContains(response, "Another center already accepted")
        self.assertEqual(self.ping("Gulshan").response, DispatchPing.Response.EXPIRED)

    def test_when_every_center_declines_the_reporter_is_told_to_call(self):
        for name in self.centers:
            self.decline(name)
        response = self.status_page()
        self.assertContains(response, "No cooling center is available right now.")
        self.assertContains(response, 'href="tel:1122"')
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, IncidentReport.Status.OPEN)


class CallbackNumberTests(DispatchTestBase):
    """Decided on #29: an optional number the helping center can call back. Only pinged centers and admins see it."""

    REPORT_URL = reverse("incidents:report_emergency")

    def setUp(self):
        super().setUp()
        cache.clear()  # so these reports don't count against the anonymous-report limit of other tests

    def send_report(self, contact):
        self.client.logout()
        return self.client.post(self.REPORT_URL, {
            "latitude": PIN[0], "longitude": PIN[1], "victim_status": "conscious", "reporter_contact": contact,
        })

    def test_the_report_form_asks_for_it_as_optional(self):
        response = self.client.get(self.REPORT_URL)
        self.assertContains(response, 'name="reporter_contact"')
        self.assertContains(response, 'type="tel"')
        self.assertContains(response, "Only the centers asked to help can see it.")
        self.assertFalse(response.context["form"].fields["reporter_contact"].required)

    def test_the_number_is_saved_in_one_format(self):
        self.send_report("+92 300 1234567")
        self.assertEqual(IncidentReport.objects.latest("created_at").reporter_contact, "03001234567")

    def test_a_report_without_a_number_still_goes_through(self):
        response = self.send_report("")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(IncidentReport.objects.latest("created_at").reporter_contact, "")

    def test_a_wrong_number_is_refused_with_a_clear_message(self):
        count = IncidentReport.objects.count()
        response = self.send_report("12345")
        self.assertContains(response, "Enter a Pakistani mobile number")
        self.assertEqual(IncidentReport.objects.count(), count)

    def set_number(self):
        IncidentReport.objects.filter(pk=self.report.pk).update(reporter_contact="03001234567")

    def test_pinged_centers_can_call_it(self):
        self.set_number()
        self.assertContains(self.requests_page("Gulshan"), 'href="tel:03001234567"')

    def test_the_accepting_center_still_sees_it_but_the_others_no_longer_do(self):
        self.set_number()
        self.accept("Edhi Point")
        self.assertContains(self.requests_page("Edhi Point"), 'href="tel:03001234567"')
        self.assertNotContains(self.requests_page("Gulshan"), "03001234567")

    def test_the_status_page_does_not_show_it(self):
        self.set_number()
        self.assertNotContains(self.status_page(), "03001234567")

    def test_admins_see_it_in_django_admin(self):
        self.set_number()
        self.client.force_login(User.objects.create_superuser(username="contact_admin", password="TestPass123!"))
        response = self.client.get(reverse("admin:incidents_incidentreport_change", args=[self.report.pk]))
        self.assertContains(response, "03001234567")
        self.assertContains(response, "Callback number")


class TryAgainTests(DispatchTestBase):
    """Decided on #30: wireframe 07b's "Try again" asks more centers about the same report."""

    def setUp(self):
        # A report made while every center was closed, so nobody was asked.
        CoolingCenter.objects.update(status="closed")
        super().setUp()
        self.assertFalse(self.report.pings.exists())

    def try_again(self):
        self.client.logout()
        return self.client.post(reverse("incidents:try_again", args=[self.report.public_id]), follow=True)

    def test_it_is_offered_when_no_center_is_available(self):
        response = self.status_page()
        self.assertContains(response, "No cooling center is available right now.")
        self.assertContains(response, f'action="{reverse("incidents:try_again", args=[self.report.public_id])}"')
        self.assertContains(response, "Try again")

    def test_it_asks_centers_that_opened_since(self):
        CoolingCenter.objects.filter(name="Gulshan").update(status="open")
        response = self.try_again()
        self.assertEqual([ping.center.name for ping in self.report.pings.all()], ["Gulshan"])
        self.assertContains(response, "Sent to 1 more cooling center.")
        self.assertContains(response, "Waiting for a center to accept.")
        self.assertEqual(IncidentReport.objects.count(), 1)  # the same report, not a new one

    def test_it_skips_centers_already_asked(self):
        CoolingCenter.objects.filter(name__in=["Edhi Point", "Gulshan"]).update(status="open")
        self.try_again()
        for name in ("Edhi Point", "Gulshan"):
            self.decline(name)
        CoolingCenter.objects.filter(name="Korangi").update(status="open")
        response = self.try_again()
        self.assertContains(response, "Sent to 1 more cooling center.")
        self.assertEqual(
            sorted(self.report.pings.values_list("center__name", "response")),
            [("Edhi Point", "declined"), ("Gulshan", "declined"), ("Korangi", "pending")],
        )

    def test_with_still_nothing_available_it_says_call(self):
        response = self.try_again()
        self.assertContains(response, "Still no cooling center is available. Call Rescue 1122 or Edhi 115 now.")
        self.assertFalse(self.report.pings.exists())

    def test_not_while_a_center_is_still_answering_or_after_one_accepted(self):
        CoolingCenter.objects.filter(name="Edhi Point").update(status="open")
        self.try_again()
        CoolingCenter.objects.update(status="open")
        self.assertNotContains(self.status_page(), "Try again")
        self.assertContains(self.try_again(), "Your report is still waiting for a center to answer.")
        self.accept("Edhi Point")
        self.assertContains(self.try_again(), "A center already accepted your report.")
        self.assertEqual(self.report.pings.count(), 1)

    def test_it_must_be_posted(self):
        url = reverse("incidents:try_again", args=[self.report.public_id])
        self.assertEqual(self.client.get(url).status_code, 405)
        bad = reverse("incidents:try_again", args=["00000000-0000-0000-0000-000000000000"])
        self.assertEqual(self.client.post(bad).status_code, 404)

    def test_a_routing_error_still_shows_the_call_message(self):
        with mock.patch("incidents.views.route_incident", side_effect=RuntimeError("boom")), \
                self.assertLogs("incidents.views", level="ERROR"):
            response = self.try_again()
        self.assertContains(response, "Still no cooling center is available.")


class NewRequestAlertTests(DispatchTestBase):
    """Decided on #30: volunteers are alerted to waiting requests on any page, e.g. My centers."""

    def test_volunteers_get_the_alert_on_their_other_pages(self):
        self.client.force_login(self.volunteers["Gulshan"])
        for url in (reverse("cooling_points:my_cooling_centers"), reverse("home")):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, 'id="requests-alert"')
                self.assertContains(response, f'data-refresh-url="{REQUESTS_DATA_URL}"')
                self.assertContains(response, "incidents/js/requests_alert.js")
                self.assertContains(response, f'href="{REQUESTS_URL}"')

    def test_nobody_else_gets_it(self):
        admin_user = User.objects.create_user(username="alert_admin", password="TestPass123!", role="admin")
        for user in (None, self.worker, admin_user):
            with self.subTest(user=user):
                self.client.logout()
                if user:
                    self.client.force_login(user)
                self.assertNotContains(self.client.get(reverse("home")), 'id="requests-alert"')

    def test_it_counts_only_requests_still_waiting_for_this_volunteer(self):
        self.client.force_login(self.volunteers["Gulshan"])
        self.assertEqual(self.client.get(REQUESTS_DATA_URL).json()["waiting"], 1)
        self.accept("Edhi Point")
        self.client.force_login(self.volunteers["Gulshan"])
        self.assertEqual(self.client.get(REQUESTS_DATA_URL).json()["waiting"], 0)
