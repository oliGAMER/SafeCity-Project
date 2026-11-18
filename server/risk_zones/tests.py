from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import RiskZone

TRIANGLE = [[24.86, 67.00], [24.87, 67.02], [24.85, 67.03]]


class RiskZoneTestBase(TestCase):

    def setUp(self):
        User = get_user_model()
        self.admin_user = User.objects.create_user(
            username="zone_admin", password="TestPass123!", role="admin"
        )
        self.volunteer = User.objects.create_user(
            username="zone_volunteer", password="TestPass123!", role="volunteer"
        )
        self.worker = User.objects.create_user(
            username="zone_worker", password="TestPass123!", role="worker"
        )
        self.zone = RiskZone.objects.create(name="Lyari", boundary=TRIANGLE)


class RiskZonePermissionTests(RiskZoneTestBase):

    def test_admin_can_view_zone_list(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("risk_zones:zone_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Lyari")

    def test_non_admins_get_403_everywhere(self):
        urls = [
            ("get", reverse("risk_zones:zone_list")),
            ("get", reverse("risk_zones:create_zone")),
            ("get", reverse("risk_zones:edit_zone", args=[self.zone.id])),
            ("post", reverse("risk_zones:archive_zone", args=[self.zone.id])),
        ]
        for user in (self.volunteer, self.worker):
            self.client.force_login(user)
            for method, url in urls:
                with self.subTest(user=user.username, url=url):
                    response = getattr(self.client, method)(url)
                    self.assertEqual(response.status_code, 403)
        self.zone.refresh_from_db()
        self.assertFalse(self.zone.is_archived)


class RiskZoneCreateEditTests(RiskZoneTestBase):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin_user)
        self.create_url = reverse("risk_zones:create_zone")

    def test_admin_can_create_zone(self):
        data = {"name": "Korangi", "boundary": '[[24.8,67.1],[24.9,67.2],[24.8,67.3]]'}
        response = self.client.post(self.create_url, data, follow=True)
        self.assertRedirects(response, reverse("risk_zones:zone_list"))
        self.assertContains(response, "Korangi created.")
        zone = RiskZone.objects.get(name="Korangi")
        self.assertEqual(zone.current_severity, "none")
        self.assertFalse(zone.is_archived)

    def test_zone_needs_at_least_three_points(self):
        data = {"name": "Tiny", "boundary": "[[24.8,67.1],[24.9,67.2]]"}
        response = self.client.post(self.create_url, data)
        self.assertContains(response, "Draw at least 3 points.")
        self.assertFalse(RiskZone.objects.filter(name="Tiny").exists())

    def test_zone_needs_a_boundary(self):
        response = self.client.post(self.create_url, {"name": "Empty", "boundary": ""})
        self.assertContains(response, "Draw the zone on the map.")
        self.assertFalse(RiskZone.objects.filter(name="Empty").exists())

    def test_out_of_range_point_is_rejected(self):
        data = {"name": "Bad", "boundary": "[[124.8,67.1],[24.9,67.2],[24.8,67.3]]"}
        response = self.client.post(self.create_url, data)
        self.assertContains(response, "invalid point")
        self.assertFalse(RiskZone.objects.filter(name="Bad").exists())

    def test_cannot_set_severity_from_the_form(self):
        data = {
            "name": "Sneaky",
            "boundary": "[[24.8,67.1],[24.9,67.2],[24.8,67.3]]",
            "current_severity": "emergency",
        }
        self.client.post(self.create_url, data)
        self.assertEqual(RiskZone.objects.get(name="Sneaky").current_severity, "none")

    def test_admin_can_edit_zone(self):
        url = reverse("risk_zones:edit_zone", args=[self.zone.id])
        data = {"name": "Lyari East", "boundary": "[[24.8,67.1],[24.9,67.2],[24.8,67.3]]"}
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse("risk_zones:zone_list"))
        self.zone.refresh_from_db()
        self.assertEqual(self.zone.name, "Lyari East")
        self.assertEqual(self.zone.boundary[0], [24.8, 67.1])

    def test_edit_page_shows_existing_boundary(self):
        response = self.client.get(reverse("risk_zones:edit_zone", args=[self.zone.id]))
        self.assertContains(response, "24.86")


class RiskZoneArchiveTests(RiskZoneTestBase):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin_user)
        self.archive_url = reverse("risk_zones:archive_zone", args=[self.zone.id])

    def test_admin_can_archive_zone_and_row_is_kept(self):
        response = self.client.post(self.archive_url, follow=True)
        self.assertContains(response, "Lyari archived.")
        self.zone.refresh_from_db()
        self.assertTrue(self.zone.is_archived)
        self.assertTrue(RiskZone.objects.filter(pk=self.zone.pk).exists())

    def test_archived_zone_is_hidden_from_list(self):
        self.client.post(self.archive_url)
        response = self.client.get(reverse("risk_zones:zone_list"))
        self.assertNotIn(self.zone, response.context["zones"])

    def test_archived_zone_cannot_be_edited_or_archived_again(self):
        self.client.post(self.archive_url)
        edit = self.client.get(reverse("risk_zones:edit_zone", args=[self.zone.id]))
        again = self.client.post(self.archive_url)
        self.assertEqual(edit.status_code, 404)
        self.assertEqual(again.status_code, 404)

    def test_archive_requires_post(self):
        response = self.client.get(self.archive_url)
        self.assertEqual(response.status_code, 405)
        self.zone.refresh_from_db()
        self.assertFalse(self.zone.is_archived)
