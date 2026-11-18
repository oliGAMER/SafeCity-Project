import io
import json
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import RiskZone
from .weather import WeatherError, fetch_current_weather, heat_index_celsius, update_zone_weather

FETCH = "risk_zones.weather.fetch_current_weather"


def make_zone(name="Lyari", lat="24.860000", lng="67.000000", radius=1000, **extra):
    return RiskZone.objects.create(
        name=name,
        center_latitude=Decimal(lat),
        center_longitude=Decimal(lng),
        radius_meters=radius,
        **extra,
    )


def fake_response(payload):
    return io.BytesIO(json.dumps(payload).encode())


class HeatIndexTests(SimpleTestCase):

    def test_hot_humid_day_matches_the_nws_table(self):
        # NWS chart: about 105 F (40.6 C) at 90 F (32.2 C) and 70% humidity.
        self.assertAlmostEqual(heat_index_celsius(32.2, 70), 41.0, delta=1.0)

    def test_cool_day_feels_like_the_air_temperature(self):
        self.assertAlmostEqual(heat_index_celsius(20, 50), 19.4, delta=1.0)

    def test_more_humidity_feels_hotter(self):
        self.assertGreater(heat_index_celsius(36, 80), heat_index_celsius(36, 30))

    def test_extreme_karachi_heat(self):
        self.assertGreater(heat_index_celsius(40, 40), 45)


class FetchCurrentWeatherTests(SimpleTestCase):

    @mock.patch("risk_zones.weather.urllib.request.urlopen")
    def test_reads_temperature_and_humidity(self, urlopen):
        urlopen.return_value = fake_response(
            {"current": {"temperature_2m": 36.4, "relative_humidity_2m": 61}}
        )
        self.assertEqual(fetch_current_weather(24.86, 67.01), (36.4, 61.0))
        url = urlopen.call_args.args[0]
        self.assertIn("latitude=24.86", url)
        self.assertIn("longitude=67.01", url)

    @mock.patch("risk_zones.weather.urllib.request.urlopen", side_effect=OSError("no network"))
    def test_network_failure_raises_weather_error(self, urlopen):
        with self.assertRaises(WeatherError):
            fetch_current_weather(24.86, 67.01)

    @mock.patch("risk_zones.weather.urllib.request.urlopen")
    def test_garbage_response_raises_weather_error(self, urlopen):
        urlopen.return_value = io.BytesIO(b"<html>not json</html>")
        with self.assertRaises(WeatherError):
            fetch_current_weather(24.86, 67.01)

    @mock.patch("risk_zones.weather.urllib.request.urlopen")
    def test_missing_fields_raise_weather_error(self, urlopen):
        urlopen.return_value = fake_response({"current": {"temperature_2m": 30}})
        with self.assertRaises(WeatherError):
            fetch_current_weather(24.86, 67.01)

    @mock.patch("risk_zones.weather.urllib.request.urlopen")
    def test_unrealistic_reading_is_rejected(self, urlopen):
        urlopen.return_value = fake_response(
            {"current": {"temperature_2m": 400, "relative_humidity_2m": 50}}
        )
        with self.assertRaises(WeatherError):
            fetch_current_weather(24.86, 67.01)


class UpdateZoneWeatherTests(TestCase):

    def setUp(self):
        self.zone = make_zone()

    @mock.patch(FETCH, return_value=(38.0, 60.0))
    def test_reading_is_stored_with_heat_index(self, fetch):
        update_zone_weather(self.zone)

        self.zone.refresh_from_db()
        self.assertEqual(self.zone.latest_temperature, Decimal("38.0"))
        self.assertEqual(self.zone.latest_humidity, 60)
        self.assertAlmostEqual(float(self.zone.latest_heat_index), heat_index_celsius(38, 60), places=1)
        self.assertIsNotNone(self.zone.weather_updated_at)

    @mock.patch(FETCH, return_value=(38.0, 60.0))
    def test_the_circle_center_is_the_query_point(self, fetch):
        update_zone_weather(self.zone)
        lat, lng = fetch.call_args.args
        self.assertAlmostEqual(lat, 24.86, places=4)
        self.assertAlmostEqual(lng, 67.0, places=4)

    @mock.patch(FETCH, side_effect=WeatherError("down"))
    def test_failure_keeps_the_last_reading(self, fetch):
        earlier = timezone.now() - timedelta(hours=2)
        RiskZone.objects.filter(pk=self.zone.pk).update(
            latest_temperature=Decimal("33.0"),
            latest_humidity=50,
            latest_heat_index=Decimal("35.00"),
            weather_updated_at=earlier,
        )
        self.zone.refresh_from_db()

        with self.assertRaises(WeatherError):
            update_zone_weather(self.zone)

        self.zone.refresh_from_db()
        self.assertEqual(self.zone.latest_temperature, Decimal("33.0"))
        self.assertEqual(self.zone.latest_heat_index, Decimal("35.00"))
        self.assertEqual(self.zone.weather_updated_at, earlier)


class FetchWeatherCommandTests(TestCase):

    def setUp(self):
        self.karachi = make_zone("Lyari", "24.860000", "67.000000")
        self.far = make_zone("Far away", "30.000000", "70.000000")

    def run_command(self):
        out, err = io.StringIO(), io.StringIO()
        call_command("fetch_weather", stdout=out, stderr=err)
        return out.getvalue(), err.getvalue()

    @mock.patch(FETCH, return_value=(37.0, 55.0))
    def test_updates_every_active_zone(self, fetch):
        out, err = self.run_command()

        for zone in (self.karachi, self.far):
            zone.refresh_from_db()
            self.assertEqual(zone.latest_temperature, Decimal("37.0"))
        self.assertIn("2 zone(s), 0 failed", out)

    @mock.patch(FETCH, return_value=(37.0, 55.0))
    def test_archived_zones_are_skipped(self, fetch):
        self.far.is_archived = True
        self.far.save(update_fields=["is_archived"])

        self.run_command()

        self.far.refresh_from_db()
        self.assertIsNone(self.far.weather_updated_at)
        self.assertEqual(fetch.call_count, 1)

    def test_one_failing_zone_does_not_stop_the_others(self):
        def fake_fetch(lat, lng):
            if lat > 29:
                raise WeatherError("down")
            return 37.0, 55.0

        with mock.patch(FETCH, side_effect=fake_fetch):
            out, err = self.run_command()

        self.karachi.refresh_from_db()
        self.far.refresh_from_db()
        self.assertEqual(self.karachi.latest_temperature, Decimal("37.0"))
        self.assertIsNone(self.far.weather_updated_at)
        self.assertIn("Far away", err)
        self.assertIn("1 zone(s), 1 failed", out)

    @mock.patch(FETCH, side_effect=WeatherError("down"))
    def test_command_fails_when_nothing_could_be_updated(self, fetch):
        with self.assertRaises(CommandError):
            self.run_command()


class RefreshWeatherViewTests(TestCase):

    def setUp(self):
        User = get_user_model()
        self.admin_user = User.objects.create_user(
            username="refresh_admin", password="TestPass123!", role="admin"
        )
        self.volunteer = User.objects.create_user(
            username="refresh_volunteer", password="TestPass123!", role="volunteer"
        )
        self.zone = make_zone()
        self.url = reverse("risk_zones:refresh_weather")

    def test_list_page_has_a_refresh_button_for_admins(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("risk_zones:zone_list"))
        self.assertContains(response, f'action="{self.url}"')
        self.assertContains(response, "Refresh weather")

    @mock.patch(FETCH, return_value=(37.0, 55.0))
    def test_admin_can_refresh_weather(self, fetch):
        self.client.force_login(self.admin_user)

        response = self.client.post(self.url, follow=True)

        self.assertRedirects(response, reverse("risk_zones:zone_list"))
        self.assertContains(response, "Weather updated for 1 zone(s).")
        self.zone.refresh_from_db()
        self.assertEqual(self.zone.latest_temperature, Decimal("37.0"))

    @mock.patch(FETCH, side_effect=WeatherError("down"))
    def test_failed_refresh_is_logged_and_keeps_the_last_reading(self, fetch):
        RiskZone.objects.filter(pk=self.zone.pk).update(
            latest_temperature=Decimal("33.0"), weather_updated_at=timezone.now()
        )
        self.client.force_login(self.admin_user)

        with self.assertLogs("risk_zones.weather", level="WARNING") as logs:
            response = self.client.post(self.url, follow=True)

        self.assertIn("Lyari", logs.output[0])
        self.assertContains(response, "last readings were kept")
        self.zone.refresh_from_db()
        self.assertEqual(self.zone.latest_temperature, Decimal("33.0"))

    def test_non_admins_cannot_refresh(self):
        self.client.force_login(self.volunteer)
        self.assertEqual(self.client.post(self.url).status_code, 403)

    def test_refresh_requires_post(self):
        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.get(self.url).status_code, 405)


class ZoneListWeatherTests(TestCase):

    def test_list_shows_reading_and_its_age(self):
        User = get_user_model()
        admin_user = User.objects.create_user(
            username="weather_admin", password="TestPass123!", role="admin"
        )
        make_zone(
            "Lyari",
            latest_temperature=Decimal("36.5"),
            latest_humidity=62,
            latest_heat_index=Decimal("44.10"),
            weather_updated_at=timezone.now() - timedelta(hours=3),
        )
        make_zone("Never fetched", "25.500000", "67.000000")
        self.client.force_login(admin_user)

        response = self.client.get(reverse("risk_zones:zone_list"))

        self.assertContains(response, "36.5")
        self.assertContains(response, "62%")
        self.assertContains(response, "3\u00a0hours ago")
        self.assertContains(response, "No reading yet")