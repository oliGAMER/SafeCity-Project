from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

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

    def test_admin_sees_pending_centers(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("home"))
        self.assertContains(response, reverse("cooling_points:pending_cooling_centers"))
        self.assertNotContains(response, reverse("cooling_points:my_cooling_centers"))
