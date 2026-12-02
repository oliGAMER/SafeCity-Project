from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from cooling_points.models import CoolingCenter
from risk_zones.models import RiskZone

from .dispatch import route_incident
from .models import DispatchPing, DispatchSettings, IncidentReport, zone_for_point

User = get_user_model()
REPORT_URL = reverse("incidents:report_emergency")
DISCLAIMER = "SafeCity supplements, and does not replace, local emergency services."


class FreshCacheTestCase(TestCase):
    """Clears the anonymous-report counter, so tests don't use up each other's spam limit."""

    def setUp(self):
        super().setUp()
        cache.clear()


class ReportEmergencyTests(FreshCacheTestCase):
    """US-4.1: anyone can report a heat emergency with a pin and the person's status."""

    @classmethod
    def setUpTestData(cls):
        cls.worker = User.objects.create_user(username="report_worker", password="TestPass123!", role="worker")

    def valid_data(self, **changes):
        data = {"latitude": "24.852921", "longitude": "67.020605", "victim_status": "unconscious", "note": ""}
        data.update(changes)
        return data

    # Card item 2: no account needed; 3 taps (pin, status, send)
    def test_guests_can_open_the_report_page(self):
        response = self.client.get(REPORT_URL)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, DISCLAIMER)

    def test_page_has_the_map_three_statuses_and_send(self):
        response = self.client.get(REPORT_URL)
        self.assertContains(response, 'id="report-map"')
        self.assertContains(response, 'id="use-my-location"')
        self.assertContains(response, 'name="victim_status"', count=3)
        self.assertContains(response, "Send report")

    def test_page_has_a_fallback_if_the_map_fails(self):
        response = self.client.get(REPORT_URL)
        self.assertContains(response, 'id="report-map-fallback"')
        self.assertContains(response, '<strong>Map loading…</strong>', html=False)
        self.assertContains(response, "data-report-form")

    def test_bystander_can_report_without_an_account(self):
        response = self.client.post(REPORT_URL, self.valid_data())
        report = IncidentReport.objects.get()
        self.assertRedirects(response, reverse("incidents:report_received", args=[report.public_id]))
        self.assertIsNone(report.reporter)
        self.assertEqual(report.status, "open")
        self.assertEqual(report.victim_status, "unconscious")

    def test_logged_in_worker_is_recorded_as_reporter(self):
        self.client.force_login(self.worker)
        self.client.post(REPORT_URL, self.valid_data())
        self.assertEqual(IncidentReport.objects.get().reporter, self.worker)

    # Card item 1: pin and status required, note optional
    def test_pin_is_required(self):
        response = self.client.post(REPORT_URL, self.valid_data(latitude="", longitude=""))
        self.assertContains(response, "Tap the map (or use your location) to show where the person is.")
        self.assertFalse(IncidentReport.objects.exists())

    def test_status_is_required(self):
        response = self.client.post(REPORT_URL, self.valid_data(victim_status=""))
        self.assertContains(response, "Choose how the person is.")
        self.assertFalse(IncidentReport.objects.exists())

    def test_pin_outside_karachi_is_rejected(self):
        response = self.client.post(REPORT_URL, self.valid_data(latitude="31.5", longitude="74.3"))
        self.assertContains(response, "The pin must be inside Karachi.")
        self.assertFalse(IncidentReport.objects.exists())

    def test_note_is_optional_and_kept(self):
        self.client.post(REPORT_URL, self.valid_data(note="Collapsed at the bus stop"))
        self.assertEqual(IncidentReport.objects.get().note, "Collapsed at the bus stop")

    # The pin's risk zone is recorded
    def test_report_is_linked_to_the_zone_it_falls_in(self):
        RiskZone.objects.create(name="Big", center_latitude="24.86", center_longitude="67.03", radius_meters=5000)
        saddar = RiskZone.objects.create(name="Saddar", center_latitude="24.8607", center_longitude="67.0284", radius_meters=2000)
        RiskZone.objects.create(name="Old", center_latitude="24.8529", center_longitude="67.0206", radius_meters=300, is_archived=True)
        self.client.post(REPORT_URL, self.valid_data())
        self.assertEqual(IncidentReport.objects.get().risk_zone, saddar)
        self.assertIsNone(zone_for_point(25.2, 67.3))

    # Card item 3: confirmation with the report number and the disclaimer
    def test_confirmation_shows_the_number_and_the_disclaimer(self):
        response = self.client.post(REPORT_URL, self.valid_data(), follow=True)
        report = IncidentReport.objects.get()
        self.assertContains(response, f"Report #{report.pk} received")
        self.assertContains(response, DISCLAIMER)
        self.assertContains(response, 'href="tel:1122"')

    # Privacy: the confirmation address can't be guessed
    def test_confirmation_address_uses_a_random_code(self):
        response = self.client.post(REPORT_URL, self.valid_data())
        report = IncidentReport.objects.get()
        self.assertRedirects(response, f"/incidents/{report.public_id}/")
        self.assertEqual(self.client.get(f"/incidents/{report.pk}/").status_code, 404)

    def test_note_is_escaped(self):
        response = self.client.post(REPORT_URL, self.valid_data(note="<script>alert(1)</script>"), follow=True)
        self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotContains(response, "<script>alert(1)</script>", html=False)

    def test_confirmation_does_not_show_the_pin(self):
        response = self.client.post(REPORT_URL, self.valid_data(), follow=True)
        self.assertNotContains(response, "24.852921")
        self.assertNotContains(response, "67.020605")

    def test_unknown_code_is_not_found(self):
        response = self.client.get(reverse("incidents:report_received", args=["00000000-0000-0000-0000-000000000000"]))
        self.assertEqual(response.status_code, 404)

    # The button: on the home page, not again after reporting
    def test_report_button_on_home_but_not_after_reporting(self):
        self.assertContains(self.client.get(reverse("home")), f'href="{REPORT_URL}"')
        response = self.client.post(REPORT_URL, self.valid_data(), follow=True)
        self.assertNotContains(response, f'href="{REPORT_URL}"')

    # Archive, never delete (US-4.8)
    def test_incidents_cannot_be_deleted_in_django_admin(self):
        admin_user = User.objects.create_superuser(username="report_admin", password="TestPass123!")
        self.client.post(REPORT_URL, self.valid_data())
        report = IncidentReport.objects.get()
        self.client.force_login(admin_user)
        response = self.client.get(reverse("admin:incidents_incidentreport_delete", args=[report.pk]))
        self.assertEqual(response.status_code, 403)

    def test_admin_is_view_only(self):
        admin_user = User.objects.create_superuser(username="view_admin", password="TestPass123!")
        self.client.post(REPORT_URL, self.valid_data(note="Near the bus stop"))
        report = IncidentReport.objects.get()
        self.client.force_login(admin_user)
        self.assertEqual(self.client.get(reverse("admin:incidents_incidentreport_add")).status_code, 403)
        change_url = reverse("admin:incidents_incidentreport_change", args=[report.pk])
        page = self.client.get(change_url)
        self.assertContains(page, "Near the bus stop")
        self.assertNotContains(page, 'name="_save"')
        self.client.post(change_url, {"note": "Changed", "latitude": "0", "longitude": "0"})
        report.refresh_from_db()
        self.assertEqual((report.note, str(report.latitude)), ("Near the bus stop", "24.852921"))


class AutoRouteTests(FreshCacheTestCase):
    """US-4.2: a new report pings the 3 nearest available centers; volunteers see it live."""

    @classmethod
    def setUpTestData(cls):
        cls.volunteer = User.objects.create_user(username="route_volunteer", password="TestPass123!", role="volunteer")
        cls.other = User.objects.create_user(username="route_other", password="TestPass123!", role="volunteer")
        cls.worker = User.objects.create_user(username="route_worker", password="TestPass123!", role="worker")

    def make_center(self, name, latitude, manager=None, **extra):
        values = {"manager": manager or self.volunteer, "address": "Karachi", "capacity": 30,
                  "latitude": latitude, "longitude": "67.030000", "approval_status": "approved", "status": "open"}
        values.update(extra)
        return CoolingCenter.objects.create(name=name, **values)

    def report(self, **changes):
        data = {"latitude": "24.852921", "longitude": "67.020605", "victim_status": "unconscious",
                "note": "Collapsed at the bus stop"}
        data.update(changes)
        return self.client.post(REPORT_URL, data, follow=True)

    def pinged_names(self):
        return [p.center.name for p in IncidentReport.objects.latest("created_at").pings.all()]

    # Criteria 1-3: who gets pinged
    def test_the_three_nearest_available_centers_are_pinged(self):
        # Created farthest first, so this fails if the sort by distance is removed.
        for name, lat in (("4 km", "24.890000"), ("3 km", "24.880000"), ("2 km", "24.870000"), ("1 km", "24.860000")):
            self.make_center(name, lat)
        self.report()
        self.assertEqual(self.pinged_names(), ["1 km", "2 km", "3 km"])
        self.assertEqual(str(IncidentReport.objects.get().pings.first().distance_km), "1.23")

    def test_centers_not_run_by_a_volunteer_are_not_pinged(self):
        self.make_center("Admin's center", "24.853000", manager=self.worker)
        self.make_center("Volunteer's center", "24.880000")
        self.report()
        self.assertEqual(self.pinged_names(), ["Volunteer's center"])

    def test_a_routing_error_still_saves_the_report_and_says_call(self):
        self.make_center("Near", "24.860000")
        with mock.patch("incidents.views.route_incident", side_effect=RuntimeError("boom")), \
                self.assertLogs("incidents.views", level="ERROR"):
            response = self.report()
        self.assertEqual(IncidentReport.objects.count(), 1)
        self.assertContains(response, "No cooling center is available right now.")

    def test_unavailable_centers_are_never_pinged(self):
        self.make_center("Open", "24.880000")
        self.make_center("Full", "24.853000", status="full")
        self.make_center("Closed", "24.853000", status="closed")
        self.make_center("At capacity", "24.853000", capacity=2, current_occupancy=2)
        self.make_center("Pending", "24.853000", approval_status="pending")
        self.make_center("Archived", "24.853000", is_archived=True)
        self.report()
        self.assertEqual(self.pinged_names(), ["Open"])

    def test_fewer_than_three_available_pings_only_those(self):
        self.make_center("Only one", "24.860000")
        self.report()
        self.assertEqual(self.pinged_names(), ["Only one"])

    # Criterion 4: none available
    def test_no_available_center_tells_the_reporter_to_call(self):
        response = self.report()
        self.assertEqual(IncidentReport.objects.count(), 1)
        self.assertFalse(DispatchPing.objects.exists())
        self.assertContains(response, "No cooling center is available right now.")
        self.assertContains(response, 'href="tel:1122"')

    def test_reporter_sees_which_centers_were_pinged(self):
        self.make_center("Edhi Point", "24.860000")
        self.make_center("Gulshan", "24.920000")
        response = self.report()
        self.assertContains(response, "Sent to the 2 nearest cooling centers")
        self.assertContains(response, "Edhi Point")
        self.assertNotContains(response, "No cooling center is available")

    def test_a_center_is_pinged_only_once_per_report(self):
        center = self.make_center("Edhi Point", "24.860000")
        self.report()
        with self.assertRaises(IntegrityError), transaction.atomic():
            DispatchPing.objects.create(incident=IncidentReport.objects.get(), center=center, distance_km=1)

    # Criterion 5: the volunteer's dashboard
    def test_volunteer_sees_pings_for_their_own_centers_only(self):
        self.make_center("Mine", "24.860000")
        self.make_center("Theirs", "24.870000", manager=self.other)
        self.report()
        self.client.force_login(self.volunteer)
        response = self.client.get(reverse("incidents:emergency_requests"))
        self.assertContains(response, "to Mine")
        self.assertNotContains(response, "Theirs")

    def test_request_shows_status_distance_note_and_location(self):
        self.make_center("Mine", "24.860000")
        self.report()
        self.client.force_login(self.volunteer)
        response = self.client.get(reverse("incidents:emergency_requests"))
        self.assertContains(response, "Unconscious")
        self.assertContains(response, "1.2 km from Mine")
        self.assertContains(response, "Collapsed at the bus stop")
        self.assertContains(response, "destination=24.852921,67.020605")
        self.assertContains(response, "Sent just now to Mine")

    def test_requests_are_newest_first_then_nearest(self):
        self.make_center("Near", "24.860000")
        self.make_center("Far", "24.900000")
        self.report(note="First")
        self.report(note="Second")
        self.client.force_login(self.volunteer)
        pings = list(self.client.get(reverse("incidents:emergency_requests")).context["pings"])
        self.assertEqual([(p.incident.note, p.center.name) for p in pings],
                         [("Second", "Near"), ("Second", "Far"), ("First", "Near"), ("First", "Far")])

    def test_requests_data_lists_the_pending_ping_ids(self):
        self.make_center("Mine", "24.860000")
        self.report()
        self.client.force_login(self.volunteer)
        response = self.client.get(reverse("incidents:emergency_requests_data"))
        # One "id:answer" entry per listed request (US-4.3), and how many still wait for an answer.
        self.assertEqual(response.json(), {"pings": [f"{DispatchPing.objects.get().id}:pending"], "waiting": 1})
        self.assertIn("no-store", response["Cache-Control"])

    def test_requests_page_warns_when_the_connection_is_lost(self):
        self.client.force_login(self.volunteer)
        response = self.client.get(reverse("incidents:emergency_requests"))
        self.assertContains(response, 'id="requests-connection"')
        self.assertContains(response, "Can't reach SafeCity.")

    def test_requests_page_refreshes_itself(self):
        self.client.force_login(self.volunteer)
        response = self.client.get(reverse("incidents:emergency_requests"))
        self.assertContains(response, f'data-refresh-url="{reverse("incidents:emergency_requests_data")}"')
        self.assertContains(response, "incidents/js/requests_refresh.js")
        self.assertContains(response, "No emergency requests right now")

    def test_workers_get_403_and_guests_must_log_in(self):
        url = reverse("incidents:emergency_requests")
        self.assertRedirects(self.client.get(url), f'{reverse("accounts:login")}?next={url}')
        self.client.force_login(self.worker)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.get(reverse("incidents:emergency_requests_data")).status_code, 403)

    def test_volunteer_sidebar_links_to_requests(self):
        self.client.force_login(self.volunteer)
        self.assertContains(self.client.get(reverse("home")), f'href="{reverse("incidents:emergency_requests")}"')

    def test_pings_show_in_django_admin_read_only(self):
        self.make_center("Mine", "24.860000")
        self.report()
        admin_user = User.objects.create_superuser(username="route_admin", password="TestPass123!")
        self.client.force_login(admin_user)
        response = self.client.get(reverse("admin:incidents_incidentreport_change", args=[IncidentReport.objects.get().pk]))
        self.assertContains(response, "Mine")


class LowSupplyRoutingTests(FreshCacheTestCase):
    """US-2.5: centers low on an admin-chosen critical supply are pinged last, or never."""

    @classmethod
    def setUpTestData(cls):
        cls.volunteer = User.objects.create_user(username="supply_volunteer", password="TestPass123!", role="volunteer")

    def setUp(self):
        super().setUp()
        self.centers = {
            name: CoolingCenter.objects.create(
                name=name, manager=self.volunteer, address="Karachi", capacity=30,
                latitude=lat, longitude="67.030000", approval_status="approved", status="open",
                amenities="Water, Fans, First aid",
            )
            for name, lat in (("1 near", "24.860000"), ("2", "24.870000"), ("3", "24.880000"), ("4 far", "24.890000"))
        }

    def route(self):
        report = IncidentReport.objects.create(latitude="24.852921", longitude="67.020605", victim_status="conscious")
        return [ping.center.name for ping in route_incident(report)]

    def use_rule(self, rule, critical="water,first_aid"):
        rules = DispatchSettings.load()
        rules.low_supply_rule, rules.critical_supplies = rule, critical
        rules.save()

    def test_defaults_are_water_and_first_aid_deprioritized(self):
        rules = DispatchSettings.load()
        self.assertEqual(rules.critical_keys(), {"water", "first_aid"})
        self.assertEqual(rules.low_supply_rule, "deprioritize")

    def test_a_center_low_on_a_critical_supply_is_pinged_last(self):
        self.centers["1 near"].set_low_supplies(["water"])
        self.assertEqual(self.route(), ["2", "3", "4 far"])

    def test_a_non_critical_flag_does_not_change_routing(self):
        self.centers["1 near"].set_low_supplies(["fans"])
        self.assertEqual(self.route(), ["1 near", "2", "3"])

    def test_a_flag_for_an_amenity_the_center_no_longer_offers_is_ignored(self):
        center = self.centers["1 near"]
        center.set_low_supplies(["water"])
        center.amenities = "Fans, First aid"   # Water removed later
        center.save(update_fields=["amenities"])
        self.assertEqual(self.route(), ["1 near", "2", "3"])

    def test_deprioritized_centers_are_still_used_if_everyone_is_low(self):
        for center in self.centers.values():
            center.set_low_supplies(["water"])
        self.assertEqual(self.route(), ["1 near", "2", "3"])

    def test_exclude_never_pings_centers_low_on_a_critical_supply(self):
        self.use_rule("exclude")
        for name in ("1 near", "2", "3"):
            self.centers[name].set_low_supplies(["first_aid"])
        self.assertEqual(self.route(), ["4 far"])

    def test_exclude_with_nobody_left_tells_the_reporter_to_call(self):
        self.use_rule("exclude")
        for center in self.centers.values():
            center.set_low_supplies(["water"])
        response = self.client.post(REPORT_URL, {"latitude": "24.852921", "longitude": "67.020605",
                                                 "victim_status": "unconscious"}, follow=True)
        self.assertContains(response, "No cooling center is available right now.")

    def test_clearing_the_flag_restores_priority(self):
        self.centers["1 near"].set_low_supplies(["water"])
        self.centers["1 near"].set_low_supplies([])
        self.assertEqual(self.route(), ["1 near", "2", "3"])

    def test_admin_chooses_which_supplies_are_critical(self):
        self.use_rule("deprioritize", critical="fans")
        self.centers["1 near"].set_low_supplies(["fans"])
        self.assertEqual(self.route(), ["2", "3", "4 far"])

    def test_settings_page_is_a_single_record_with_checkboxes(self):
        admin_user = User.objects.create_superuser(username="supply_admin", password="TestPass123!")
        self.client.force_login(admin_user)
        response = self.client.get(reverse("admin:incidents_dispatchsettings_changelist"))
        change_url = reverse("admin:incidents_dispatchsettings_change", args=[DispatchSettings.load().pk])
        self.assertRedirects(response, change_url)
        self.client.post(change_url, {"critical_supplies": ["water", "shade"], "low_supply_rule": "exclude",
                                      "anonymous_report_limit": 20, "anonymous_report_window_minutes": 10})
        rules = DispatchSettings.load()
        self.assertEqual((rules.critical_keys(), rules.low_supply_rule), ({"water", "shade"}, "exclude"))
        self.assertEqual(self.client.get(reverse("admin:incidents_dispatchsettings_add")).status_code, 403)
        self.assertEqual(DispatchSettings.objects.count(), 1)


class AnonymousReportLimitTests(FreshCacheTestCase):
    """Spam protection: one network can send only a set number of anonymous reports in a time window."""

    DATA = {"latitude": "24.852921", "longitude": "67.020605", "victim_status": "conscious", "note": ""}

    def setUp(self):
        super().setUp()
        self.set_limit(2)

    def set_limit(self, limit, minutes=10):
        rules = DispatchSettings.load()
        rules.anonymous_report_limit, rules.anonymous_report_window_minutes = limit, minutes
        rules.save()

    def report(self, client=None, data=None):
        return (client or self.client).post(REPORT_URL, data or self.DATA)

    def test_anonymous_reports_over_the_limit_are_blocked_with_call_buttons(self):
        self.report()
        self.report()
        response = self.report()
        self.assertEqual(response.status_code, 429)
        self.assertContains(response, "Your report was <strong>not</strong> sent.", status_code=429)
        self.assertContains(response, 'href="tel:1122"', status_code=429)
        self.assertEqual(IncidentReport.objects.count(), 2)

    def test_each_network_has_its_own_limit(self):
        self.report()
        self.report()
        other_network = self.client_class(HTTP_CF_CONNECTING_IP="203.0.113.9")
        self.assertEqual(self.report(other_network).status_code, 302)
        self.assertEqual(IncidentReport.objects.count(), 3)

    def test_logged_in_users_are_never_limited(self):
        worker = User.objects.create_user(username="limit_worker", password="TestPass123!", role="worker")
        self.client.force_login(worker)
        for _ in range(3):
            self.assertEqual(self.report().status_code, 302)
        self.assertEqual(IncidentReport.objects.filter(reporter=worker).count(), 3)

    def test_invalid_forms_do_not_use_up_the_limit(self):
        for _ in range(2):
            self.assertEqual(self.report(data={"victim_status": "conscious"}).status_code, 200)
        self.assertEqual(self.report().status_code, 302)
        self.assertEqual(self.report().status_code, 302)

    def test_a_limit_of_zero_turns_it_off(self):
        self.set_limit(0)
        for _ in range(3):
            self.assertEqual(self.report().status_code, 302)
        self.assertEqual(IncidentReport.objects.count(), 3)

    def test_the_counter_resets_when_the_window_ends(self):
        self.report()
        self.report()
        self.assertEqual(self.report().status_code, 429)
        cache.clear()  # Stands in for the window ending: the counter expires from the cache.
        self.assertEqual(self.report().status_code, 302)

    def test_a_report_sent_while_another_is_being_saved_is_counted(self):
        # Two reports at the same moment: the second arrives before the first has finished.
        self.set_limit(1)
        second = []

        def second_report_meanwhile(report):
            if not second:  # only once
                second.append(None)
                second[0] = self.report(self.client_class())
            return []

        with mock.patch("incidents.views.route_incident", side_effect=second_report_meanwhile):
            self.assertEqual(self.report().status_code, 302)
        self.assertEqual(second[0].status_code, 429)
        self.assertEqual(IncidentReport.objects.count(), 1)

    def test_admin_settings_show_the_spam_section(self):
        admin_user = User.objects.create_superuser(username="limit_admin", password="TestPass123!")
        self.client.force_login(admin_user)
        change_url = reverse("admin:incidents_dispatchsettings_change", args=[DispatchSettings.load().pk])
        response = self.client.get(change_url)
        self.assertContains(response, "Spam protection: anonymous emergency reports")
        self.assertContains(response, 'name="anonymous_report_limit"')
