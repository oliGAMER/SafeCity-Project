from decimal import Decimal
from unittest import mock

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from cooling_points.models import CoolingCenter

from .alerts import (
    check_in_for,
    find_alert_zone,
    nearest_open_center,
    recent_help_requests,
    response_rates,
    work_area_matches,
)
from .geo import zone_contains
from .models import CheckIn, RiskZone, SeverityChange
from .severity import apply_severity

LYARI = (24.86, 67.0)  # the test zone's center


def make_zone(name="Lyari", lat="24.860000", lng="67.000000", radius=1000, severity="warning", **extra):
    return RiskZone.objects.create(
        name=name, center_latitude=Decimal(lat), center_longitude=Decimal(lng),
        radius_meters=radius, current_severity=severity, **extra,
    )


def make_center(manager, name="Cool Spot", lat="24.870000", lng="67.000000", **extra):
    fields = dict(
        name=name, manager=manager, address="Somewhere, Karachi", capacity=50,
        current_occupancy=0, latitude=Decimal(lat), longitude=Decimal(lng),
        status="open", approval_status="approved",
    )
    fields.update(extra)
    return CoolingCenter.objects.create(**fields)


class AlertTestBase(TestCase):

    def setUp(self):
        User = get_user_model()
        self.worker = User.objects.create_user(username="alert_worker", password="TestPass123!", role="worker")
        self.other_worker = User.objects.create_user(username="alert_worker2", password="TestPass123!", role="worker")
        self.volunteer = User.objects.create_user(username="alert_vol", password="TestPass123!", role="volunteer")
        self.admin_user = User.objects.create_user(username="alert_admin", password="TestPass123!", role="admin")
        self.url = reverse("risk_zones:worker_alert")

    def ask(self, lat=LYARI[0], lng=LYARI[1], user=None):
        self.client.force_login(user or self.worker)
        return self.client.post(self.url, {"latitude": lat, "longitude": lng})


class ZoneContainsTests(TestCase):

    def test_inside_edge_and_outside(self):
        zone = make_zone(radius=1000)
        self.assertTrue(zone_contains(zone, 24.86, 67.0))
        self.assertTrue(zone_contains(zone, 24.8650, 67.0))   # about 556 m
        self.assertFalse(zone_contains(zone, 24.8800, 67.0))  # about 2.2 km


class FindAlertZoneTests(TestCase):

    def test_only_warning_and_emergency_zones_alert(self):
        for severity, expected in (("none", None), ("watch", None), ("warning", "warning"), ("emergency", "emergency")):
            with self.subTest(severity=severity):
                RiskZone.objects.all().delete()
                make_zone(severity=severity)
                zone, basis = find_alert_zone(*LYARI)
                self.assertEqual(zone.current_severity if zone else None, expected)
                self.assertEqual(basis, "location" if expected else None)

    def test_most_severe_overlapping_zone_wins(self):
        make_zone("Warm", severity="warning")
        make_zone("Hot", "24.861000", severity="emergency")
        self.assertEqual(find_alert_zone(*LYARI)[0].name, "Hot")

    def test_archived_zones_are_ignored(self):
        make_zone(is_archived=True)
        self.assertEqual(find_alert_zone(*LYARI, work_area="Lyari"), (None, None))

    def test_point_outside_every_zone(self):
        make_zone()
        self.assertEqual(find_alert_zone(25.5, 67.0), (None, None))

    def test_work_area_covers_a_worker_with_no_location(self):
        zone = make_zone()
        self.assertEqual(find_alert_zone(work_area="Lyari Town"), (zone, "work_area"))

    def test_location_basis_wins_a_tie_with_work_area(self):
        make_zone()
        self.assertEqual(find_alert_zone(*LYARI, work_area="Lyari")[1], "location")

    def test_a_hotter_work_area_beats_a_cooler_zone_underfoot(self):
        make_zone("Lyari", severity="warning")
        hot = make_zone("Korangi", "25.500000", "67.100000", severity="emergency")
        self.assertEqual(find_alert_zone(*LYARI, work_area="Korangi"), (hot, "work_area"))


class WorkAreaMatchTests(TestCase):

    def test_matching_rules(self):
        zone = make_zone("Lyari")
        cases = [
            ("Lyari", True), ("lyari", True), ("  LYARI  ", True), ("Lyari Town", True),
            ("Old Lyari, Karachi", True), ("Lyaristan", False), ("Ilyari", False),
            ("", False), (None, False), ("Korangi", False),
        ]
        for area, expected in cases:
            with self.subTest(work_area=area):
                self.assertEqual(work_area_matches(zone, area), expected)

    def test_zone_names_with_symbols_are_matched_literally(self):
        zone = make_zone("Sector (5-C)")
        self.assertTrue(work_area_matches(zone, "North Karachi Sector (5-C)"))
        self.assertFalse(work_area_matches(zone, "Sector 5-C"))


class NearestOpenCenterTests(AlertTestBase):

    def test_picks_the_nearest_open_center(self):
        make_center(self.volunteer, "Far", "24.950000")
        make_center(self.volunteer, "Near", "24.865000")
        center, km = nearest_open_center(*LYARI)
        self.assertEqual(center.name, "Near")
        self.assertAlmostEqual(km, 0.56, places=1)

    def test_skips_centers_workers_cannot_use(self):
        make_center(self.volunteer, "Full", "24.861000", status="full", current_occupancy=50)
        make_center(self.volunteer, "Closed", "24.861000", status="closed")
        make_center(self.volunteer, "Pending", "24.861000", approval_status="pending")
        make_center(self.volunteer, "Archived", "24.861000", is_archived=True)
        make_center(self.volunteer, "Open", "24.900000")
        self.assertEqual(nearest_open_center(*LYARI)[0].name, "Open")

    def test_none_when_nothing_is_open(self):
        make_center(self.volunteer, status="closed")
        self.assertEqual(nearest_open_center(*LYARI), (None, None))


class WorkerAlertViewTests(AlertTestBase):

    def test_worker_in_a_warning_zone_gets_banner_data_with_nearest_center(self):
        make_zone(severity="warning", latest_heat_index=Decimal("44.10"))
        make_center(self.volunteer, "Near", "24.865000")
        make_center(self.volunteer, "Far", "24.950000")

        alert = self.ask().json()["alert"]

        self.assertEqual(alert["zone"]["name"], "Lyari")
        self.assertEqual(alert["zone"]["severity"], "warning")
        self.assertEqual(alert["zone"]["heat_index"], 44.1)
        self.assertEqual(alert["center"]["name"], "Near")
        self.assertEqual(alert["center"]["distance_km"], 0.6)
        self.assertEqual(alert["center"]["distance_from"], "you")
        self.assertFalse(alert["check_in"]["answered"])

    def test_emergency_zone_alerts_too(self):
        make_zone(severity="emergency")
        self.assertEqual(self.ask().json()["alert"]["zone"]["severity"], "emergency")

    def test_no_banner_for_watch_none_or_outside_zones(self):
        make_zone(severity="watch")
        self.assertIsNone(self.ask().json()["alert"])
        RiskZone.objects.update(current_severity="warning")
        self.assertIsNone(self.ask(25.5, 67.0).json()["alert"])
        self.assertEqual(CheckIn.objects.count(), 0)

    def test_banner_without_an_open_center_says_so(self):
        make_zone()
        self.assertIsNone(self.ask().json()["alert"]["center"])

    def test_bad_coordinates_are_rejected(self):
        make_zone()
        self.client.force_login(self.worker)
        for data in ({"latitude": "24.8"}, {"longitude": "67"}, {"latitude": "abc", "longitude": "67"}, {"latitude": "95", "longitude": "67"},
                     {"latitude": "24.8", "longitude": "999"}, {"latitude": "nan", "longitude": "67"}):
            with self.subTest(data=data):
                self.assertEqual(self.client.post(self.url, data).status_code, 400)

    def test_work_area_alone_triggers_the_banner_when_location_is_unavailable(self):
        make_zone(severity="emergency")
        make_center(self.volunteer, "Near", "24.865000")
        self.worker.work_area = "Lyari"
        self.worker.save()
        self.client.force_login(self.worker)

        alert = self.client.post(self.url).json()["alert"]

        self.assertEqual(alert["basis"], "work_area")
        self.assertEqual(alert["zone"]["name"], "Lyari")
        self.assertEqual(alert["center"]["name"], "Near")  # measured from the zone's center
        self.assertEqual(alert["center"]["distance_km"], 0.6)
        self.assertEqual(alert["center"]["distance_from"], "zone_center")

    def test_work_area_match_with_a_location_still_measures_from_the_worker(self):
        make_zone(severity="emergency")
        make_center(self.volunteer, "Near", "24.865000")
        self.worker.work_area = "Lyari"
        self.worker.save()
        self.client.force_login(self.worker)
        alert = self.client.post(self.url, {"latitude": 25.5, "longitude": 67.0}).json()["alert"]
        self.assertEqual(alert["basis"], "work_area")
        self.assertEqual(alert["center"]["distance_from"], "you")

    def test_no_location_and_no_work_area_means_no_banner(self):
        make_zone()
        self.client.force_login(self.worker)
        self.assertEqual(self.client.post(self.url).json(), {"alert": None})

    def test_location_banner_is_labelled_as_location(self):
        make_zone()
        self.assertEqual(self.ask().json()["alert"]["basis"], "location")

    def test_only_workers_may_ask(self):
        for user in (self.volunteer, self.admin_user):
            with self.subTest(role=user.role):
                self.assertEqual(self.ask(user=user).status_code, 403)

    def test_anonymous_is_sent_to_log_in_and_get_is_refused(self):
        self.assertEqual(self.client.post(self.url, {}).status_code, 302)
        self.client.force_login(self.worker)
        self.assertEqual(self.client.get(self.url).status_code, 405)


class CheckInPromptTests(AlertTestBase):

    def test_prompt_is_created_once_per_worker_per_warning(self):
        make_zone()
        for _ in range(3):
            self.ask()
        self.assertEqual(CheckIn.objects.filter(user=self.worker).count(), 1)
        self.ask(user=self.other_worker)
        self.assertEqual(CheckIn.objects.count(), 2)

    def test_new_prompt_when_the_severity_changes_again(self):
        zone = make_zone(severity="none", latest_heat_index=Decimal("45.00"))
        apply_severity(zone)                                  # none -> warning
        self.ask()
        zone.latest_heat_index = Decimal("55.00")
        apply_severity(zone)                                  # warning -> emergency
        self.ask()
        zone.latest_heat_index = Decimal("25.00")
        apply_severity(zone)                                  # cools down
        self.ask()
        zone.latest_heat_index = Decimal("45.00")
        apply_severity(zone)                                  # warning again
        self.ask()
        severities = list(CheckIn.objects.order_by("id").values_list("severity", flat=True))
        self.assertEqual(severities, ["warning", "emergency", "warning"])

    def test_helper_reuses_the_existing_prompt(self):
        zone = make_zone()
        self.assertEqual(check_in_for(self.worker, zone), check_in_for(self.worker, zone))


class CheckInResponseTests(AlertTestBase):

    def setUp(self):
        super().setUp()
        self.zone = make_zone()
        self.check_in = CheckIn.objects.create(user=self.worker, zone=self.zone, severity="warning")
        self.url_ok = reverse("risk_zones:check_in_respond", args=[self.check_in.pk])

    def answer(self, value, user=None):
        self.client.force_login(user or self.worker)
        return self.client.post(self.url_ok, {"response": value})

    def test_im_ok_is_logged_with_a_timestamp(self):
        response = self.answer("ok")
        self.assertEqual(response.json(), {"answered": True, "response": "ok"})
        self.check_in.refresh_from_db()
        self.assertEqual(self.check_in.response, "ok")
        self.assertIsNotNone(self.check_in.responded_at)

    def test_i_need_help_is_logged(self):
        self.answer("help")
        self.check_in.refresh_from_db()
        self.assertEqual(self.check_in.response, "help")

    def test_only_the_first_answer_counts(self):
        self.answer("help")
        self.assertEqual(self.answer("ok").json()["response"], "help")

    def test_the_banner_data_shows_it_was_answered(self):
        self.answer("ok")
        check_in = self.ask().json()["alert"]["check_in"]
        self.assertTrue(check_in["answered"])
        self.assertEqual(check_in["response"], "ok")

    def test_cannot_answer_someone_elses_check_in(self):
        self.assertEqual(self.answer("ok", user=self.other_worker).status_code, 404)
        self.check_in.refresh_from_db()
        self.assertEqual(self.check_in.response, "")

    def test_unknown_answers_are_rejected(self):
        self.assertEqual(self.answer("fine").status_code, 400)
        self.assertEqual(self.answer("").status_code, 400)

    def test_only_post_by_workers(self):
        self.client.force_login(self.worker)
        self.assertEqual(self.client.get(self.url_ok).status_code, 405)
        self.assertEqual(self.answer("ok", user=self.volunteer).status_code, 403)


class ResponseRateTests(AlertTestBase):

    def setUp(self):
        super().setUp()
        self.zone = make_zone()
        for user, answer in ((self.worker, "ok"), (self.other_worker, "help"), (self.volunteer, "")):
            check_in = CheckIn.objects.create(user=user, zone=self.zone, severity="warning")
            if answer:
                check_in.record_response(answer)

    def test_rates_per_zone_and_overall(self):
        rows, total = response_rates()
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["prompted"], rows[0]["responded"], rows[0]["ok"], rows[0]["need_help"]), (3, 2, 1, 1))
        self.assertEqual(rows[0]["rate"], 67)
        self.assertEqual(total["rate"], 67)

    def test_admin_sees_the_rates_page(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("risk_zones:response_rates"))
        self.assertContains(response, "Lyari")
        self.assertContains(response, "67%")

    def test_empty_state(self):
        CheckIn.objects.all().delete()
        self.client.force_login(self.admin_user)
        self.assertContains(self.client.get(reverse("risk_zones:response_rates")), "No check-ins yet")

    def test_workers_and_volunteers_cannot_see_the_rates(self):
        for user in (self.worker, self.volunteer):
            self.client.force_login(user)
            self.assertEqual(self.client.get(reverse("risk_zones:response_rates")).status_code, 403)


class AdminSetSeverityTests(AlertTestBase):
    """A severity set by hand in Django admin is logged like any other change."""

    def setUp(self):
        super().setUp()
        self.zone = make_zone(severity="none", latest_heat_index=Decimal("44.00"))
        self.model_admin = admin.site._registry[RiskZone]
        self.request = type("Req", (), {"user": self.admin_user})()

    def set_in_admin(self, severity):
        self.zone.refresh_from_db()
        self.zone.current_severity = severity
        self.model_admin.save_model(self.request, self.zone, None, True)

    def test_changing_severity_writes_a_history_row(self):
        self.set_in_admin("warning")
        change = SeverityChange.objects.get()
        self.assertEqual((change.zone, change.old_severity, change.new_severity), (self.zone, "none", "warning"))
        self.assertEqual(change.heat_index, Decimal("44.00"))

    def test_saving_without_a_severity_change_writes_nothing(self):
        self.set_in_admin("none")
        self.assertEqual(SeverityChange.objects.count(), 0)

    def test_a_zone_created_in_admin_with_a_level_is_logged_from_none(self):
        zone = RiskZone(name="New", center_latitude=Decimal("25.1"), center_longitude=Decimal("67.1"),
                        radius_meters=500, current_severity="emergency")
        self.model_admin.save_model(self.request, zone, None, False)
        change = SeverityChange.objects.get(zone=zone)
        self.assertEqual((change.old_severity, change.new_severity), ("none", "emergency"))

    def test_the_real_admin_form_logs_it_too(self):
        self.client.force_login(User.objects.create_superuser(username="form_admin", password="TestPass123!"))
        data = {
            "name": "Lyari", "center_latitude": "24.860000", "center_longitude": "67.000000",
            "radius_meters": "1000", "current_severity": "warning", "latest_heat_index": "44.00",
            "latest_temperature": "", "latest_humidity": "", "weather_updated_at_0": "", "weather_updated_at_1": "",
        }
        response = self.client.post(reverse("admin:risk_zones_riskzone_change", args=[self.zone.pk]), data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(SeverityChange.objects.get().new_severity, "warning")

    def test_workers_are_prompted_again_after_admin_cools_and_reheats_a_zone(self):
        self.set_in_admin("warning")
        first = self.ask().json()["alert"]["check_in"]
        self.client.post(first["respond_url"], {"response": "ok"})

        self.set_in_admin("none")
        self.set_in_admin("warning")
        second = self.ask().json()["alert"]["check_in"]

        self.assertNotEqual(first["respond_url"], second["respond_url"])
        self.assertFalse(second["answered"])
        self.assertEqual(CheckIn.objects.count(), 2)


User = get_user_model()


class CheckInLockTests(AlertTestBase):

    def test_the_zone_row_is_locked_while_a_prompt_is_looked_up_or_created(self):
        zone = make_zone()
        with mock.patch.object(RiskZone.objects, "select_for_update", wraps=RiskZone.objects.select_for_update) as lock:
            check_in_for(self.worker, zone)
        lock.assert_called_once_with()

    def test_uses_the_zones_current_level_not_a_stale_copy(self):
        stale = make_zone(severity="warning")
        RiskZone.objects.filter(pk=stale.pk).update(current_severity="emergency")
        self.assertEqual(check_in_for(self.worker, stale).severity, "emergency")

    def test_repeat_calls_make_one_prompt(self):
        zone = make_zone()
        ids = {check_in_for(self.worker, zone).pk for _ in range(5)}
        self.assertEqual(len(ids), 1)


class HelpRequestListTests(AlertTestBase):

    def setUp(self):
        super().setUp()
        self.zone = make_zone()
        self.worker.phone = "0300-1234567"
        self.worker.save()

    def help_from(self, user):
        check_in = CheckIn.objects.create(user=user, zone=self.zone, severity="warning")
        check_in.record_response("help")
        return check_in

    def test_lists_only_help_answers_newest_first(self):
        old = self.help_from(self.worker)
        CheckIn.objects.create(user=self.other_worker, zone=self.zone, severity="warning").record_response("ok")
        new = self.help_from(self.other_worker)
        self.assertEqual([c.pk for c in recent_help_requests()], [new.pk, old.pk])

    def test_limited_to_the_latest_ten(self):
        for _ in range(12):
            self.help_from(self.worker)
        self.assertEqual(len(recent_help_requests()), 10)

    def test_admin_sees_who_asked_with_their_phone(self):
        self.help_from(self.worker)
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("risk_zones:response_rates"))
        self.assertContains(response, "alert_worker")
        self.assertContains(response, 'href="tel:0300-1234567"')
        self.assertContains(response, "Lyari")

    def test_a_deleted_account_still_shows_the_request(self):
        check_in = CheckIn.objects.create(user=None, zone=self.zone, severity="warning")
        check_in.record_response("help")
        self.client.force_login(self.admin_user)
        self.assertContains(self.client.get(reverse("risk_zones:response_rates")), "Deleted account")

    def test_no_help_section_when_nobody_asked(self):
        self.client.force_login(self.admin_user)
        self.assertNotContains(self.client.get(reverse("risk_zones:response_rates")), "I need help")

    def test_rates_page_only_allows_get(self):
        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.post(reverse("risk_zones:response_rates")).status_code, 405)
