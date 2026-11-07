from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

User = get_user_model()
class RoleAccessTests(TestCase):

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

    def test_worker_cannot_access_volunteer_page(self):
        self.client.force_login(self.worker)
        response = self.client.get(reverse("volunteer"))
        self.assertEqual(response.status_code, 403)

    def test_anonymous_cannot_access_volunteer_page(self):
        response = self.client.get(reverse("volunteer"))
        login_url = reverse("accounts:login")
        volunteer_url = reverse("volunteer")
        expected_url = f"{login_url}?next={volunteer_url}"
        self.assertRedirects(response, expected_url)

    def test_volunteer_can_access_page(self):
        self.client.force_login(self.volunteer)
        response = self.client.get(reverse("volunteer"))
        self.assertEqual(response.status_code, 200)
