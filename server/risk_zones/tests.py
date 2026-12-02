from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from core.test_utils import confirm_button, confirm_buttons

from .geo import find_overlaps, zones_overlap
from .models import RiskZone


def make_zone(name="Lyari", lat="24.860000", lng="67.000000", radius=1000, **extra):
    return RiskZone.objects.create(
        name=name,
        center_latitude=Decimal(lat),
        center_longitude=Decimal(lng),
        radius_meters=radius,
        **extra,
    )


def zone_data(name="Korangi", lat="24.8", lng="67.1", radius="1500"):
    return {
        "name": name,
        "center_latitude": lat,
        "center_longitude": lng,
        "radius_meters": radius,
    }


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
        self.zone = make_zone()


class OverlapTests(TestCase):

    def test_close_circles_overlap(self):
        a = make_zone("A", "24.860000", "67.000000", 1000)
        b = make_zone("B", "24.865000", "67.000000", 1000)  # about 556 m away
        self.assertTrue(zones_overlap(a, b))

    def test_far_circles_do_not_overlap(self):
        a = make_zone("A", "24.860000", "67.000000", 1000)
        b = make_zone("B", "25.500000", "67.000000", 1000)
        self.assertFalse(zones_overlap(a, b))

    def test_a_circle_inside_another_counts_as_overlap(self):
        big = make_zone("Big", radius=5000)
        small = make_zone("Small", "24.861000", "67.001000", 200)
        self.assertTrue(zones_overlap(big, small))

    def test_find_overlaps_lists_both_sides(self):
        a = make_zone("A", "24.860000", "67.000000", 1000)
        b = make_zone("B", "24.865000", "67.000000", 1000)
        c = make_zone("C", "25.500000", "67.000000", 1000)
        result = find_overlaps([a, b, c])
        self.assertEqual(result[a.pk], [b])
        self.assertEqual(result[b.pk], [a])
        self.assertEqual(result[c.pk], [])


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


class RiskZoneListTests(RiskZoneTestBase):

    def test_list_shows_current_severity_and_radius(self):
        make_zone("Hot zone", "25.500000", "67.000000", 2500, current_severity="warning")
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("risk_zones:zone_list"))
        self.assertContains(response, "Hot zone")
        self.assertContains(response, "Warning")
        self.assertContains(response, "2500 m")

    def test_list_flags_overlapping_zones(self):
        make_zone("Korangi", "24.865000", "67.000000", 1000)
        make_zone("Faraway", "25.500000", "67.000000", 1000)
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("risk_zones:zone_list"))
        self.assertContains(response, "Overlaps with Korangi")
        self.assertContains(response, "Overlaps with Lyari")
        self.assertNotContains(response, "Overlaps with Faraway")


class RiskZoneCreateEditTests(RiskZoneTestBase):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin_user)
        self.create_url = reverse("risk_zones:create_zone")

    def test_admin_can_create_a_circle_zone(self):
        response = self.client.post(self.create_url, zone_data(), follow=True)
        self.assertRedirects(response, reverse("risk_zones:zone_list"))
        self.assertContains(response, "Korangi created.")
        zone = RiskZone.objects.get(name="Korangi")
        self.assertEqual(zone.center_latitude, Decimal("24.8"))
        self.assertEqual(zone.center_longitude, Decimal("67.1"))
        self.assertEqual(zone.radius_meters, 1500)
        self.assertEqual(zone.current_severity, "none")
        self.assertFalse(zone.is_archived)

    def test_create_page_has_the_map_and_a_default_radius(self):
        response = self.client.get(self.create_url)
        self.assertContains(response, 'id="map"')
        self.assertContains(response, 'value="1000"')

    def test_zone_needs_a_center(self):
        data = zone_data(lat="", lng="")
        response = self.client.post(self.create_url, data)
        self.assertContains(response, "Click the zone&#x27;s center on the map.")
        self.assertFalse(RiskZone.objects.filter(name="Korangi").exists())

    def test_radius_is_required(self):
        response = self.client.post(self.create_url, zone_data(radius=""))
        self.assertContains(response, "This field is required.")
        self.assertFalse(RiskZone.objects.filter(name="Korangi").exists())

    def test_radius_cannot_be_too_small_or_too_large(self):
        for radius, message in (("50", "greater than or equal to 100"), ("30000", "less than or equal to 25000")):
            with self.subTest(radius=radius):
                response = self.client.post(self.create_url, zone_data(radius=radius))
                self.assertContains(response, message)
        self.assertFalse(RiskZone.objects.filter(name="Korangi").exists())

    def test_center_must_be_a_real_place_on_earth(self):
        response = self.client.post(self.create_url, zone_data(lat="124.8"))
        self.assertContains(response, "less than or equal to 90")
        self.assertFalse(RiskZone.objects.filter(name="Korangi").exists())

    def test_cannot_set_severity_from_the_form(self):
        data = {**zone_data("Sneaky"), "current_severity": "emergency"}
        self.client.post(self.create_url, data)
        self.assertEqual(RiskZone.objects.get(name="Sneaky").current_severity, "none")

    def test_overlapping_zone_is_saved_with_a_warning(self):
        data = zone_data("Korangi", lat="24.865000", lng="67.000000", radius="1000")
        response = self.client.post(self.create_url, data, follow=True)
        self.assertTrue(RiskZone.objects.filter(name="Korangi").exists())
        self.assertContains(response, "Korangi overlaps with Lyari")

    def test_separate_zone_gets_no_warning(self):
        response = self.client.post(self.create_url, zone_data(), follow=True)
        self.assertNotContains(response, "overlaps with")

    def test_admin_can_edit_zone(self):
        url = reverse("risk_zones:edit_zone", args=[self.zone.id])
        data = zone_data("Lyari East", lat="24.9", lng="67.2", radius="2000")
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse("risk_zones:zone_list"))
        self.zone.refresh_from_db()
        self.assertEqual(self.zone.name, "Lyari East")
        self.assertEqual(self.zone.radius_meters, 2000)
        self.assertEqual(self.zone.center_latitude, Decimal("24.9"))

    def test_edit_page_shows_existing_center_and_radius(self):
        response = self.client.get(reverse("risk_zones:edit_zone", args=[self.zone.id]))
        self.assertContains(response, "24.860000")
        self.assertContains(response, "67.000000")
        self.assertContains(response, 'value="1000"')

    def test_editing_a_zone_into_an_overlap_warns(self):
        make_zone("Korangi", "25.500000", "67.000000", 1000)
        url = reverse("risk_zones:edit_zone", args=[self.zone.id])
        data = zone_data("Lyari", lat="25.500000", lng="67.000000", radius="1000")
        response = self.client.post(url, data, follow=True)
        self.assertContains(response, "Lyari overlaps with Korangi")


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

    def test_archived_zone_no_longer_counts_as_an_overlap(self):
        make_zone("Korangi", "24.865000", "67.000000", 1000)
        self.client.post(self.archive_url)
        response = self.client.get(reverse("risk_zones:zone_list"))
        self.assertNotContains(response, "Overlaps with")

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


class AdminCannotDeleteZonesTests(TestCase):
    """Django admin archives zones like the zones page does; it can't delete them."""

    def setUp(self):
        User = get_user_model()
        self.superuser = User.objects.create_superuser(username="site_admin", password="TestPass123!")
        self.zone = make_zone()
        self.client.force_login(self.superuser)

    def test_delete_page_is_refused(self):
        response = self.client.post(
            reverse("admin:risk_zones_riskzone_delete", args=[self.zone.id]), {"post": "yes"}
        )

        self.assertEqual(response.status_code, 403)
        self.assertTrue(RiskZone.objects.filter(pk=self.zone.pk).exists())

    def test_list_has_no_delete_action(self):
        response = self.client.get(reverse("admin:risk_zones_riskzone_changelist"))

        self.assertNotContains(response, "delete_selected")


class ZoneConfirmationTests(RiskZoneTestBase):
    """Archiving or editing a zone asks "Are you sure?" first; creating one doesn't."""

    def test_archive_asks_first_on_the_list_and_the_edit_page(self):
        self.client.force_login(self.admin_user)
        for url in (reverse("risk_zones:zone_list"), reverse("risk_zones:edit_zone", args=[self.zone.id])):
            with self.subTest(url=url):
                button = confirm_button(self.client.get(url), "Archive Lyari?")
                self.assertIn("won't get weather updates", button["data-confirm-body"])
                self.assertIn("data-confirm-danger", button)

    def test_saving_an_existing_zone_asks_first(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("risk_zones:edit_zone", args=[self.zone.id]))
        self.assertEqual(confirm_button(response, "Save changes to Lyari?")["data-confirm-ok"], "Save changes")

    def test_creating_a_zone_does_not_ask(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("risk_zones:create_zone"))
        self.assertEqual(confirm_buttons(response), [])
        self.assertNotContains(response, 'id="sc-confirm"')
