import io
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import RiskZone, SeverityChange
from .severity import apply_severity, severity_for_heat_index
from .weather import WeatherError, heat_index_celsius, refresh_all_zones, update_zone_weather

FETCH = "risk_zones.weather.fetch_current_weather"


def make_zone(name="Lyari", lat="24.860000", lng="67.000000", radius=1000, **extra):
    return RiskZone.objects.create(
        name=name,
        center_latitude=Decimal(lat),
        center_longitude=Decimal(lng),
        radius_meters=radius,
        **extra,
    )


class SeverityThresholdTests(SimpleTestCase):

    def test_levels_follow_the_nws_categories(self):
        cases = [
            (None, "none"),
            (20, "none"),
            (32.1, "none"),
            (32.2, "watch"),     # 90 F
            (39.3, "watch"),
            (39.4, "warning"),   # 103 F
            (51.6, "warning"),
            (51.7, "emergency"),  # 125 F
            (60, "emergency"),
        ]
        for heat_index, expected in cases:
            with self.subTest(heat_index=heat_index):
                self.assertEqual(severity_for_heat_index(heat_index), expected)

    def test_accepts_decimals_like_the_database_returns(self):
        self.assertEqual(severity_for_heat_index(Decimal("45.00")), "warning")

    def test_real_heat_index_values(self):
        self.assertEqual(severity_for_heat_index(heat_index_celsius(25, 40)), "none")
        self.assertEqual(severity_for_heat_index(heat_index_celsius(33, 55)), "watch")
        self.assertEqual(severity_for_heat_index(heat_index_celsius(40, 40)), "warning")
        self.assertEqual(severity_for_heat_index(heat_index_celsius(46, 60)), "emergency")


class ApplySeverityTests(TestCase):

    def test_change_is_saved_and_recorded_with_a_timestamp(self):
        zone = make_zone(latest_heat_index=Decimal("45.00"))
        before = timezone.now()

        change = apply_severity(zone)

        zone.refresh_from_db()
        self.assertEqual(zone.current_severity, "warning")
        self.assertEqual((change.old_severity, change.new_severity), ("none", "warning"))
        self.assertEqual(change.heat_index, Decimal("45.00"))
        self.assertGreaterEqual(change.changed_at, before)
        self.assertEqual(SeverityChange.objects.filter(zone=zone).count(), 1)

    def test_no_change_means_no_history_row(self):
        zone = make_zone(latest_heat_index=Decimal("20.00"))
        self.assertIsNone(apply_severity(zone))
        self.assertEqual(SeverityChange.objects.count(), 0)

    def test_same_level_twice_records_once(self):
        zone = make_zone(latest_heat_index=Decimal("45.00"))
        apply_severity(zone)
        self.assertIsNone(apply_severity(zone))
        self.assertEqual(SeverityChange.objects.count(), 1)

    def test_cooling_down_is_recorded_too(self):
        zone = make_zone(latest_heat_index=Decimal("45.00"))
        apply_severity(zone)
        zone.latest_heat_index = Decimal("25.00")
        change = apply_severity(zone)
        self.assertEqual((change.old_severity, change.new_severity), ("warning", "none"))

    def test_history_is_newest_first(self):
        zone = make_zone(latest_heat_index=Decimal("45.00"))
        apply_severity(zone)
        zone.latest_heat_index = Decimal("55.00")
        apply_severity(zone)
        newest = zone.severity_changes.first()
        self.assertEqual(newest.new_severity, "emergency")


class SeverityAfterWeatherFetchTests(TestCase):

    def setUp(self):
        self.zone = make_zone()

    @mock.patch(FETCH, return_value=(40.0, 40.0))
    def test_severity_updates_after_a_fetch(self, fetch):
        update_zone_weather(self.zone)
        self.zone.refresh_from_db()
        self.assertEqual(self.zone.current_severity, "warning")
        self.assertEqual(self.zone.severity_changes.count(), 1)

    @mock.patch(FETCH, return_value=(25.0, 40.0))
    def test_a_mild_reading_stays_none_and_logs_nothing(self, fetch):
        update_zone_weather(self.zone)
        self.zone.refresh_from_db()
        self.assertEqual(self.zone.current_severity, "none")
        self.assertEqual(self.zone.severity_changes.count(), 0)

    def test_severity_follows_the_weather_up_and_down(self):
        for reading, expected in (((33.0, 55.0), "watch"), ((46.0, 60.0), "emergency"), ((25.0, 40.0), "none")):
            with mock.patch(FETCH, return_value=reading):
                update_zone_weather(self.zone)
            self.zone.refresh_from_db()
            self.assertEqual(self.zone.current_severity, expected)
        self.assertEqual(self.zone.severity_changes.count(), 3)

    @mock.patch(FETCH, side_effect=WeatherError("down"))
    def test_failed_fetch_keeps_severity(self, fetch):
        RiskZone.objects.filter(pk=self.zone.pk).update(
            current_severity="warning", latest_heat_index=Decimal("45.00")
        )
        self.zone.refresh_from_db()
        with self.assertRaises(WeatherError):
            update_zone_weather(self.zone)
        self.zone.refresh_from_db()
        self.assertEqual(self.zone.current_severity, "warning")
        self.assertEqual(self.zone.severity_changes.count(), 0)

    def test_refresh_all_zones_updates_each_zones_severity(self):
        hot = make_zone("Hot", "25.000000", "67.000000")
        mild = make_zone("Mild", "30.000000", "70.000000")
        with mock.patch(FETCH, side_effect=lambda lat, lng: (25.0, 40.0) if lat > 29 else (40.0, 40.0)):
            refresh_all_zones()
        hot.refresh_from_db()
        mild.refresh_from_db()
        self.assertEqual(hot.current_severity, "warning")
        self.assertEqual(mild.current_severity, "none")

    @mock.patch(FETCH, return_value=(40.0, 40.0))
    def test_command_reports_severity(self, fetch):
        out = io.StringIO()
        call_command("fetch_weather", stdout=out, stderr=io.StringIO())
        self.assertIn("severity Warning", out.getvalue())


class HeatMapTests(TestCase):

    def setUp(self):
        User = get_user_model()
        self.users = {
            role: User.objects.create_user(username=f"map_{role}", password="TestPass123!", role=role)
            for role in ("admin", "volunteer", "worker")
        }
        self.zone = make_zone(
            current_severity="warning",
            latest_heat_index=Decimal("44.10"),
            latest_temperature=Decimal("38.5"),
            latest_humidity=55,
            weather_updated_at=timezone.now() - timedelta(minutes=5),
        )
        self.page = reverse("risk_zones:heat_map")
        self.data = reverse("risk_zones:heat_map_data")

    def test_anonymous_visitors_are_sent_to_log_in(self):
        for url in (self.page, self.data):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 302)

    def test_every_role_can_see_the_map(self):
        for role, user in self.users.items():
            with self.subTest(role=role):
                self.client.force_login(user)
                self.assertEqual(self.client.get(self.page).status_code, 200)
                self.assertEqual(self.client.get(self.data).status_code, 200)

    def test_page_has_a_map_a_legend_and_a_10_second_refresh(self):
        self.client.force_login(self.users["worker"])
        response = self.client.get(self.page)
        self.assertContains(response, 'id="heat-map"')
        for label in ("None", "Watch", "Warning", "Emergency"):
            self.assertContains(response, f"</span>{label}</li>")
        self.assertContains(response, "const REFRESH_MS = 10000;")
        self.assertContains(response, self.data)

    def test_data_lists_zones_with_severity_and_reading(self):
        self.client.force_login(self.users["worker"])
        zone = self.client.get(self.data).json()["zones"][0]
        self.assertEqual(zone["name"], "Lyari")
        self.assertEqual(zone["severity"], "warning")
        self.assertEqual(zone["severity_label"], "Warning")
        self.assertEqual(zone["radius_meters"], 1000)
        self.assertAlmostEqual(zone["latitude"], 24.86)
        self.assertAlmostEqual(zone["longitude"], 67.0)
        self.assertEqual(zone["heat_index"], 44.1)
        self.assertEqual(zone["temperature"], 38.5)
        self.assertEqual(zone["humidity"], 55)

    def test_zone_without_a_reading_has_null_values(self):
        make_zone("Fresh", "25.500000", "67.000000")
        self.client.force_login(self.users["worker"])
        fresh = [z for z in self.client.get(self.data).json()["zones"] if z["name"] == "Fresh"][0]
        self.assertEqual(fresh["severity"], "none")
        self.assertIsNone(fresh["heat_index"])
        self.assertIsNone(fresh["weather_updated_at"])

    def test_archived_zones_are_left_off_the_map(self):
        make_zone("Old", "25.500000", "67.000000", is_archived=True)
        self.client.force_login(self.users["worker"])
        names = [z["name"] for z in self.client.get(self.data).json()["zones"]]
        self.assertEqual(names, ["Lyari"])

    def test_map_shows_new_severity_on_the_next_poll(self):
        self.client.force_login(self.users["worker"])
        with mock.patch(FETCH, return_value=(46.0, 60.0)):
            update_zone_weather(RiskZone.objects.get(pk=self.zone.pk))
        zone = self.client.get(self.data).json()["zones"][0]
        self.assertEqual(zone["severity"], "emergency")

    def test_data_is_never_cached(self):
        self.client.force_login(self.users["worker"])
        self.assertIn("no-store", self.client.get(self.data)["Cache-Control"])

    def test_map_pages_only_allow_get(self):
        self.client.force_login(self.users["worker"])
        self.assertEqual(self.client.post(self.page).status_code, 405)
        self.assertEqual(self.client.post(self.data).status_code, 405)


class SeverityChangeAdminTests(TestCase):

    def test_history_is_read_only_in_admin(self):
        User = get_user_model()
        superuser = User.objects.create_superuser(username="hist_admin", password="TestPass123!")
        zone = make_zone(latest_heat_index=Decimal("45.00"))
        change = apply_severity(zone)
        self.client.force_login(superuser)

        listing = self.client.get(reverse("admin:risk_zones_severitychange_changelist"))
        add = self.client.get(reverse("admin:risk_zones_severitychange_add"))
        delete = self.client.post(
            reverse("admin:risk_zones_severitychange_delete", args=[change.pk]), {"post": "yes"}
        )

        self.assertEqual(listing.status_code, 200)
        self.assertContains(listing, "Lyari")
        self.assertEqual(add.status_code, 403)
        self.assertEqual(delete.status_code, 403)
        self.assertTrue(SeverityChange.objects.filter(pk=change.pk).exists())
