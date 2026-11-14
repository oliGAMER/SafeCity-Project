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
