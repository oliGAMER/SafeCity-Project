from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from risk_zones.models import RiskZone

from .models import IncidentReport, zone_for_point

User = get_user_model()
REPORT_URL = reverse("incidents:report_emergency")
DISCLAIMER = "SafeCity supplements, and does not replace, local emergency services."


class ReportEmergencyTests(TestCase):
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
