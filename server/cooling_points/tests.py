from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from .models import CoolingCenter


class CoolingCenterRegistrationTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.volunteer = User.objects.create_user(
            username="testvolunteer",
            password="TestPass123!",
            role="volunteer"
        )

        self.worker = User.objects.create_user(
            username="testworker",
            password="TestPass123!",
            role="worker"
        )

        self.url = reverse("cooling_points:register_cooling_center")

        self.valid_data = {
            "name": "Saddar Cooling Center",
            "address": "Saddar, Karachi",
            "latitude": "24.860700",
            "longitude": "67.001100",
            "capacity": 50,
            "amenities": "Water, Shade",
        }

    def test_volunteer_can_register_center(self):
        self.client.force_login(self.volunteer)

        response = self.client.post(self.url, self.valid_data)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(CoolingCenter.objects.count(), 1)

        center = CoolingCenter.objects.first()

        self.assertEqual(center.manager, self.volunteer)
        self.assertEqual(center.approval_status, "pending")
        self.assertEqual(center.status, "closed")

    def test_worker_cannot_register_center(self):
        self.client.force_login(self.worker)

        response = self.client.post(self.url, self.valid_data)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(CoolingCenter.objects.count(), 0)

    def test_volunteer_cannot_set_approval_or_manager(self):
        self.client.force_login(self.volunteer)

        data = self.valid_data.copy()
        data["approval_status"] = "approved"
        data["manager"] = self.worker.pk

        self.client.post(self.url, data)

        center = CoolingCenter.objects.get()

        self.assertEqual(center.manager, self.volunteer)
        self.assertEqual(center.approval_status, "pending")


class CoolingCenterVerificationTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.admin_user = User.objects.create_user(
            username="test_admin",
            password="TestPassword123!",
            role="admin"
        )

        self.volunteer_user = User.objects.create_user(
            username="test_volunteer",
            password="TestPassword123!",
            role="volunteer"
        )

        self.worker_user = User.objects.create_user(
            username="test_worker",
            password="TestPassword123!",
            role="worker"
        )

        self.center = CoolingCenter.objects.create(
            name="Test Cooling Center",
            manager=self.volunteer_user,
            address="Karachi",
            capacity=50,
            latitude=24.8607,
            longitude=67.0011,
        )

    def test_admin_can_view_pending_centers(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(
            reverse("cooling_points:pending_cooling_centers")
        )

        self.assertEqual(response.status_code, 200)

    def test_volunteer_cannot_view_pending_centers(self):
        self.client.force_login(self.volunteer_user)

        response = self.client.get(
            reverse("cooling_points:pending_cooling_centers")
        )

        self.assertEqual(response.status_code, 403)

    def test_worker_cannot_view_pending_centers(self):
        self.client.force_login(self.worker_user)
        response = self.client.get(
            reverse("cooling_points:pending_cooling_centers")
        )
        self.assertEqual(response.status_code, 403)

    def test_volunteer_cannot_approve_center(self):
        self.client.force_login(self.volunteer_user)

        url = reverse(
            "cooling_points:approve_cooling_center",
            args=[self.center.id]
        )

        response = self.client.post(url)

        self.assertEqual(response.status_code, 403)

        self.center.refresh_from_db() # we want to check saved database state so reload for that 

        self.assertEqual(
            self.center.approval_status,
            "pending"
        )

    def test_volunteer_cannot_reject_center(self):
        self.client.force_login(self.volunteer_user)

        url = reverse(
            "cooling_points:reject_cooling_center",
            args=[self.center.id]
        )

        response = self.client.post(url)

        self.assertEqual(response.status_code, 403)

        self.center.refresh_from_db()

        self.assertEqual(
            self.center.approval_status,
            "pending"
        )


    def test_admin_can_approve_center(self):
        self.client.force_login(self.admin_user)

        url = reverse(
            "cooling_points:approve_cooling_center",
            args=[self.center.id]
        )

        response = self.client.post(url)

        self.assertEqual(response.status_code, 302)

        self.center.refresh_from_db()

        self.assertEqual(self.center.approval_status, "approved")
        self.assertEqual(self.center.status, "closed")