import re
from decimal import Decimal
from pathlib import Path

from django.conf import settings

from django.contrib.staticfiles import finders

from django.test import SimpleTestCase, TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from .geo import distance_km

User = get_user_model()


class RoleAccessTests(TestCase):
    """role_required on real pages: My centers is volunteer-only, Pending centers is admin-only."""

    @classmethod
    def setUpTestData(cls):
        cls.worker = User.objects.create_user(
            username="rbac_test_worker",
            password="test-only-password",
            role="worker"
        )
        cls.volunteer = User.objects.create_user(
            username="rbac_test_volunteer",
            password="test-only-password",
            role="volunteer"
        )
        cls.admin_user = User.objects.create_user(
            username="rbac_test_admin",
            password="test-only-password",
            role="admin"
        )
        cls.volunteer_url = reverse("cooling_points:my_cooling_centers")
        cls.admin_url = reverse("cooling_points:pending_cooling_centers")

    def test_worker_cannot_access_volunteer_page(self):
        self.client.force_login(self.worker)
        response = self.client.get(self.volunteer_url)
        self.assertEqual(response.status_code, 403)

    def test_anonymous_is_sent_to_login(self):
        response = self.client.get(self.volunteer_url)
        login_url = reverse("accounts:login")
        self.assertRedirects(response, f"{login_url}?next={self.volunteer_url}")

    def test_volunteer_can_access_volunteer_page(self):
        self.client.force_login(self.volunteer)
        response = self.client.get(self.volunteer_url)
        self.assertEqual(response.status_code, 200)

    def test_volunteer_cannot_access_admin_page(self):
        self.client.force_login(self.volunteer)
        response = self.client.get(self.admin_url)
        self.assertEqual(response.status_code, 403)

    def test_admin_can_access_admin_page(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(self.admin_url)
        self.assertEqual(response.status_code, 200)


class HomePageLinkTests(TestCase):
    """Every page a role can use is reachable from the home page."""

    @classmethod
    def setUpTestData(cls):
        cls.volunteer = User.objects.create_user(
            username="home_volunteer", password="test-only-password", role="volunteer"
        )
        cls.admin_user = User.objects.create_user(
            username="home_admin", password="test-only-password", role="admin"
        )

    def test_guest_sees_login_and_register(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, reverse("accounts:login"))
        self.assertContains(response, reverse("accounts:register"))

    def test_volunteer_sees_center_pages(self):
        self.client.force_login(self.volunteer)
        response = self.client.get(reverse("home"))
        self.assertContains(response, reverse("cooling_points:my_cooling_centers"))
        self.assertContains(response, reverse("cooling_points:register_cooling_center"))
        self.assertNotContains(response, reverse("cooling_points:pending_cooling_centers"))
        self.assertNotContains(response, f'href="{reverse("risk_zones:zone_list")}"')

    def test_admin_sees_pending_centers_and_risk_zones(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("home"))
        self.assertContains(response, reverse("cooling_points:pending_cooling_centers"))
        self.assertContains(response, reverse("risk_zones:zone_list"))
        self.assertNotContains(response, reverse("cooling_points:my_cooling_centers"))


class HomeMapLinkTests(TestCase):
    """US-3.3: every signed-in role can reach the heat risk map from the home page."""

    def test_every_role_sees_the_map_link(self):
        for role in ("worker", "volunteer", "admin"):
            with self.subTest(role=role):
                user = User.objects.create_user(
                    username=f"map_link_{role}", password="test-only-password", role=role
                )
                self.client.force_login(user)
                response = self.client.get(reverse("home"))
                self.assertContains(response, f'href="{reverse("risk_zones:heat_map")}"')


class HeatAlertHomeTests(TestCase):
    """US-3.4: workers get the heat warning banner area on the home page; other roles do not."""

    def test_only_workers_get_the_banner_area_and_script(self):
        for role, expected in (("worker", True), ("volunteer", False), ("admin", False)):
            with self.subTest(role=role):
                user = User.objects.create_user(
                    username=f"alert_home_{role}", password="test-only-password", role=role
                )
                self.client.force_login(user)
                response = self.client.get(reverse("home"))
                if expected:
                    self.assertContains(response, 'id="heat-alert"')
                    self.assertContains(response, reverse("risk_zones:worker_alert"))
                    self.assertContains(response, f'data-help-url="{reverse("incidents:report_emergency")}"')
                    self.assertContains(response, "risk_zones/js/heat_alert.js")
                else:
                    self.assertNotContains(response, 'id="heat-alert"')
                    self.assertNotContains(response, "risk_zones/js/heat_alert.js")

    def test_guest_gets_no_banner_area(self):
        self.assertNotContains(self.client.get(reverse("home")), 'id="heat-alert"')

    def test_admin_home_links_to_severity_history(self):
        admin_user = User.objects.create_user(
            username="history_home_admin", password="test-only-password", role="admin"
        )
        self.client.force_login(admin_user)
        self.assertContains(self.client.get(reverse("home")), f'href="{reverse("risk_zones:severity_history")}"')

    def test_admin_home_links_to_check_in_rates(self):
        admin_user = User.objects.create_user(
            username="rates_home_admin", password="test-only-password", role="admin"
        )
        self.client.force_login(admin_user)
        self.assertContains(self.client.get(reverse("home")), f'href="{reverse("risk_zones:response_rates")}"')


class BaseLayoutTests(TestCase):
    """The shared layout: theme assets, role-based sidebar, active link, logout and messages."""

    @classmethod
    def setUpTestData(cls):
        cls.worker = User.objects.create_user(
            username="layout_worker", password="test-only-password", role="worker"
        )
        cls.volunteer = User.objects.create_user(
            username="layout_volunteer", password="test-only-password", role="volunteer"
        )

    def test_pages_load_bootstrap_and_theme(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "bootstrap@5.3.3/dist/css/bootstrap.min.css")
        self.assertContains(response, "core/css/safecity.css")

    def test_map_tiles_are_sent_the_site_address(self):
        # OpenStreetMap blocks tile requests that carry no Referer (the US-2.1 pin map).
        response = self.client.get(reverse("home"))
        self.assertEqual(response.headers["Referrer-Policy"], "strict-origin-when-cross-origin")

    def test_guest_gets_no_sidebar_or_logout(self):
        response = self.client.get(reverse("home"))
        self.assertNotContains(response, 'id="sc-nav"')
        self.assertNotContains(response, reverse("accounts:logout"))

    def test_signed_in_user_gets_sidebar_with_logout(self):
        self.client.force_login(self.worker)
        response = self.client.get(reverse("home"))
        self.assertContains(response, 'id="sc-nav"')
        self.assertContains(response, f'action="{reverse("accounts:logout")}"')

    def test_worker_sidebar_has_no_volunteer_or_admin_pages(self):
        self.client.force_login(self.worker)
        response = self.client.get(reverse("home"))
        self.assertNotContains(response, reverse("cooling_points:my_cooling_centers"))
        self.assertNotContains(response, reverse("cooling_points:pending_cooling_centers"))
        self.assertNotContains(response, f'href="{reverse("risk_zones:zone_list")}"')

    def test_current_page_is_marked_in_sidebar(self):
        self.client.force_login(self.volunteer)
        url = reverse("cooling_points:my_cooling_centers")
        response = self.client.get(url)
        self.assertContains(response, f'class="nav-link active" href="{url}" aria-current="page"', html=False)
        self.assertContains(response, 'aria-current="page"', count=1)

    def test_top_bar_shows_name_and_role(self):
        self.client.force_login(self.volunteer)
        response = self.client.get(reverse("home"))
        self.assertContains(response, "layout_volunteer")
        self.assertContains(response, "(Volunteer)")


class ThemeToggleTests(TestCase):
    """Light/dark mode: light by default, a toggle on every page, the saved choice applied early."""

    @classmethod
    def setUpTestData(cls):
        cls.worker = User.objects.create_user(
            username="theme_worker", password="test-only-password", role="worker"
        )

    def test_light_is_the_default(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, '<html lang="en">', html=False)
        self.assertNotContains(response, 'data-bs-theme="dark"', html=False)
        self.assertContains(response, 'aria-pressed="false"', html=False)

    def test_toggle_is_in_the_top_bar_for_guests_and_signed_in_users(self):
        self.assertContains(self.client.get(reverse("home")), "data-theme-toggle", count=1)
        self.client.force_login(self.worker)
        self.assertContains(self.client.get(reverse("home")), "data-theme-toggle", count=1)

    def test_toggle_is_on_the_log_in_and_register_pages(self):
        for name in ("accounts:login", "accounts:register"):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertContains(response, 'class="sc-auth-tools"', html=False)
                self.assertContains(response, "data-theme-toggle", count=1)

    def test_toggle_is_an_accessible_toggle_button(self):
        response = self.client.get(reverse("home"))
        self.assertContains(
            response,
            'class="btn sc-icon-btn sc-theme-toggle" data-theme-toggle aria-pressed="false" aria-label="Dark mode"',
            html=False,
        )

    def test_saved_choice_is_applied_before_the_stylesheets(self):
        # No flash: the <head> script runs before any CSS loads.
        page = self.client.get(reverse("home")).content.decode()
        self.assertLess(page.index('localStorage.getItem("sc-theme")'), page.index("bootstrap.min.css"))
        self.assertIn("core/js/theme.js", page)


class ThemeStylesheetTests(SimpleTestCase):
    """The dark colors in safecity.css, read straight from the file."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with open(finders.find("core/css/safecity.css"), encoding="utf-8") as f:
            cls.css = f.read()
        cls.dark = re.search(r':root\[data-bs-theme="dark"\] \{(.*?)\n\}', cls.css, re.S).group(1)

    def test_dark_theme_redefines_the_main_colors(self):
        for name in ("--sc-ink", "--sc-bg", "--sc-surface", "--sc-heat", "--sc-danger", "--sc-ok", "--sc-warn"):
            with self.subTest(color=name):
                self.assertIn(f"{name}:", self.dark)

    def test_emergency_red_is_the_same_in_both_themes(self):
        self.assertIn("--sc-emergency: #b91c1c;", self.css)
        self.assertNotIn("--sc-emergency", self.dark)
        self.assertIn("--bs-btn-bg: var(--sc-emergency);", self.css)

    def test_dark_maps_filter_only_the_tiles(self):
        self.assertIn(':root[data-bs-theme="dark"] .leaflet-tile-pane {', self.css)
        self.assertNotIn(".leaflet-overlay-pane", self.css)
        self.assertNotIn(".leaflet-marker-pane", self.css)


class FormStylingTests(TestCase):

    def test_fields_get_bootstrap_classes(self):
        response = self.client.get(reverse("accounts:register"))
        self.assertContains(response, 'class="form-control"', html=False)
        self.assertContains(response, 'class="form-check-input"', html=False)

    def test_invalid_field_is_marked(self):
        response = self.client.post(reverse("accounts:register"), {"username": ""})
        self.assertContains(response, "is-invalid")
        self.assertContains(response, 'aria-invalid="true"')

    def test_wrong_password_shows_error_alert(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "nobody", "password": "wrong"}
        )
        self.assertContains(response, 'class="alert alert-danger"')


class DistanceTests(SimpleTestCase):
    """core/geo.py: distances used to sort centers (US-2.6)."""

    def test_same_point_is_zero(self):
        self.assertEqual(distance_km(24.8607, 67.0011, 24.8607, 67.0011), 0)

    def test_one_degree_of_latitude_is_about_111_km(self):
        self.assertAlmostEqual(distance_km(24, 67, 25, 67), 111.19, places=1)

    def test_distance_is_the_same_both_ways(self):
        there = distance_km(24.8607, 67.0011, 24.9180, 67.0971)
        back = distance_km(24.9180, 67.0971, 24.8607, 67.0011)
        self.assertAlmostEqual(there, back)

    def test_accepts_decimal_values_from_the_database(self):
        km = distance_km(Decimal("24.860700"), Decimal("67.001100"), 24.9180, 67.0971)
        self.assertAlmostEqual(km, 11.7, places=0)


class ConfirmDialogTests(TestCase):
    """The shared "Are you sure?" dialog (core/partials/confirm_dialog.html)."""

    def test_dialog_is_labelled_and_cancel_comes_first(self):
        volunteer = User.objects.create_user(username="confirm_vol", password="test-only-password", role="volunteer")
        self.client.force_login(volunteer)
        page = self.client.get(reverse("cooling_points:my_cooling_centers")).content.decode()
        dialog = page[page.index('id="sc-confirm"'):]
        self.assertIn('aria-labelledby="sc-confirm-title"', dialog)
        self.assertIn('aria-describedby="sc-confirm-body"', dialog)
        self.assertLess(dialog.index("data-confirm-cancel"), dialog.index("data-confirm-ok"))
        self.assertIn("core/js/confirm.js", page)

    def test_no_browser_confirm_popups_are_left(self):
        # Every confirmation goes through the SafeCity dialog, not window.confirm().
        for template in Path(settings.BASE_DIR).rglob("templates/**/*.html"):
            with self.subTest(template=template.name):
                self.assertNotIn("confirm(", template.read_text(encoding="utf-8"))
