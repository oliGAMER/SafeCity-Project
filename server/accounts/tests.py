from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class SuperuserRoleTests(TestCase):

    def test_createsuperuser_gets_admin_role(self):
        superuser = User.objects.create_superuser(
            username="test_superuser",
            email="superuser@example.com",
            password="TestPass123!",
        )

        self.assertEqual(superuser.role, "admin")

    def test_superuser_can_open_admin_only_pages(self):
        superuser = User.objects.create_superuser(
            username="test_superuser",
            email="superuser@example.com",
            password="TestPass123!",
        )
        self.client.force_login(superuser)

        response = self.client.get(reverse("cooling_points:pending_cooling_centers"))

        self.assertEqual(response.status_code, 200)

    def test_regular_user_still_defaults_to_worker(self):
        user = User.objects.create_user(username="test_plain", password="TestPass123!")

        self.assertEqual(user.role, "worker")


class AdminSiteTests(TestCase):

    def setUp(self):
        self.superuser = User.objects.create_superuser(
            username="site_admin",
            email="site_admin@example.com",
            password="TestPass123!",
        )
        self.client.force_login(self.superuser)

    def test_admin_pages_load_for_users_and_centers(self):
        urls = [
            reverse("admin:accounts_user_changelist"),
            reverse("admin:accounts_user_add"),
            reverse("admin:accounts_user_change", args=[self.superuser.pk]),
            reverse("admin:cooling_points_coolingcenter_changelist"),
            reverse("admin:cooling_points_coolingcenter_add"),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_user_change_page_shows_role(self):
        response = self.client.get(
            reverse("admin:accounts_user_change", args=[self.superuser.pk])
        )

        self.assertContains(response, 'name="role"')
