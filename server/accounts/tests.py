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


class RegistrationTests(TestCase):

    def setUp(self):
        self.url = reverse("accounts:register")
        self.valid_data = {
            "username": "new_worker",
            "email": "new_worker@example.com",
            "phone": "03001234567",
            "work_area": "Saddar",
            "role": "worker",
            "password1": "Str0ng-Test-Pass!",
            "password2": "Str0ng-Test-Pass!",
        }

    def test_register_page_links_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("accounts:login"))

    def test_worker_can_register_and_is_told_to_log_in(self):
        response = self.client.post(self.url, self.valid_data, follow=True)

        self.assertRedirects(response, reverse("accounts:login"))
        self.assertContains(response, "Account created. Log in to continue.")
        user = User.objects.get(username="new_worker")
        self.assertEqual(user.role, "worker")
        self.assertEqual(user.work_area, "Saddar")

    def test_volunteer_can_register(self):
        data = {**self.valid_data, "username": "new_volunteer", "role": "volunteer"}

        self.client.post(self.url, data)

        self.assertEqual(User.objects.get(username="new_volunteer").role, "volunteer")

    def test_nobody_can_self_register_as_admin(self):
        data = {**self.valid_data, "role": "admin"}

        response = self.client.post(self.url, data)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="new_worker").exists())


class LoginLogoutTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username="login_worker", password="TestPass123!")

    def test_login_page_links_to_register(self):
        response = self.client.get(reverse("accounts:login"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("accounts:register"))

    def test_login_redirects_home(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "login_worker", "password": "TestPass123!"},
        )

        self.assertRedirects(response, reverse("home"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_wrong_password_does_not_log_in(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "login_worker", "password": "wrong-password"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_ends_session(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse("accounts:logout"))

        self.assertRedirects(response, reverse("home"))
        self.assertNotIn("_auth_user_id", self.client.session)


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
