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

        self.assertRedirects(response, reverse("cooling_points:my_cooling_centers"))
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

    def test_volunteer_sees_confirmation_after_registering(self):
        self.client.force_login(self.volunteer)

        response = self.client.post(self.url, self.valid_data, follow=True)

        self.assertContains(response, "Cooling center submitted for approval.")
        self.assertContains(response, "Saddar Cooling Center")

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

    def test_admin_sees_confirmation_after_approving(self):
        self.client.force_login(self.admin_user)

        response = self.client.post(
            reverse("cooling_points:approve_cooling_center", args=[self.center.id]),
            follow=True,
        )

        self.assertContains(response, "Test Cooling Center approved.")

    def test_admin_can_reject_center(self):
        self.client.force_login(self.admin_user)

        url = reverse(
            "cooling_points:reject_cooling_center",
            args=[self.center.id]
        )

        response = self.client.post(url, follow=True)

        self.assertRedirects(response, reverse("cooling_points:pending_cooling_centers"))
        self.assertContains(response, "Test Cooling Center rejected.")

        self.center.refresh_from_db()

        self.assertEqual(self.center.approval_status, "rejected")

    def test_already_decided_center_cannot_be_approved_again(self):
        self.center.approval_status = "rejected"
        self.center.save(update_fields=["approval_status"])
        self.client.force_login(self.admin_user)

        response = self.client.post(
            reverse("cooling_points:approve_cooling_center", args=[self.center.id])
        )

        self.assertEqual(response.status_code, 404)
        self.center.refresh_from_db()
        self.assertEqual(self.center.approval_status, "rejected")

class CoolingCenterManagementTests(TestCase):
    def setUp(self):
        User = get_user_model()

        self.volunteer = User.objects.create_user(
            username="volunteer1",
            password="TestPass123!",
            role="volunteer"
        )

        self.other_volunteer = User.objects.create_user(
            username="volunteer2",
            password="TestPass123!",
            role="volunteer"
        )

        self.worker = User.objects.create_user(
            username="worker1",
            password="TestPass123!",
            role="worker"
        )

        self.center = CoolingCenter.objects.create(
            name="Saddar Cooling Center",
            manager=self.volunteer,
            address="Saddar, Karachi",
            capacity=50,
            current_occupancy=10,
            latitude=24.8607,
            longitude=67.0011,
        )   

    def test_volunteer_can_view_own_centers(self):
        self.client.force_login(self.volunteer)

        url = reverse("cooling_points:my_cooling_centers")

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertContains(response, "Saddar Cooling Center")

    def test_volunteer_cannot_view_other_centers(self):
        self.others_center = CoolingCenter.objects.create(
            name="Clifton Cooling Center",
            manager=self.other_volunteer,
            address="Clifton, Karachi",
            capacity=20,
            current_occupancy=15,
            latitude=24.8607,
            longitude=67.0011,
        )

        self.client.force_login(self.volunteer)
        response = self.client.get(reverse("cooling_points:my_cooling_centers"))
        self.assertContains(response, "Saddar Cooling Center")
        self.assertNotContains(response, "Clifton Cooling Center")

    def test_worker_cannot_view_my_centers(self):
        self.client.force_login(self.worker)

        url = reverse("cooling_points:my_cooling_centers")
        response = self.client.get(url)

        self.assertEqual(response.status_code, 403)

    def test_volunteer_can_edit_own_center(self):
        self.client.force_login(self.volunteer)

        url = reverse(
            "cooling_points:edit_cooling_center",
            args=[self.center.id]
        )

        data = {
            "name": "Updated Saddar Cooling Center",
            "address": "Saddar, Karachi",
            "latitude": "24.860700",
            "longitude": "67.001100",
            "capacity": 75,
            "amenities": "Water, Shade",
        }

        response = self.client.post(url, data)

        self.assertEqual(response.status_code, 302)

        self.center.refresh_from_db()

        self.assertEqual(
            self.center.name,
            "Updated Saddar Cooling Center"
        )
        self.assertEqual(self.center.capacity, 75)

    def test_volunteer_cannot_edit_other_center(self):
        self.client.force_login(self.other_volunteer)

        url = reverse(
            "cooling_points:edit_cooling_center",
            args=[self.center.id]
        )

        data = {
            "name": "Hacked Center Name",
            "address": "Modified Address",
            "latitude": "24.860700",
            "longitude": "67.001100",
            "capacity": 100,
            "amenities": "Modified",
        }

        response = self.client.post(url, data)

        self.assertEqual(response.status_code, 404)

        self.center.refresh_from_db()

        self.assertEqual(
            self.center.name,
            "Saddar Cooling Center"
        )
        self.assertEqual(self.center.capacity, 50)

    def test_volunteer_can_archive_own_center(self):
        self.client.force_login(self.volunteer)

        url = reverse(
            "cooling_points:archive_cooling_center",
            args=[self.center.id]
        )

        response = self.client.post(url)

        self.assertEqual(response.status_code, 302)

        self.center.refresh_from_db()

        self.assertTrue(self.center.is_archived)
        self.assertTrue(
            CoolingCenter.objects.filter(pk=self.center.id).exists()
        )

    def test_volunteer_cannot_archive_other_center(self):
        self.client.force_login(self.other_volunteer)

        url = reverse(
            "cooling_points:archive_cooling_center",
            args=[self.center.id]
        )

        response = self.client.post(url)

        self.assertEqual(response.status_code, 404)

        self.center.refresh_from_db()

        self.assertFalse(self.center.is_archived)

    def test_archive_requires_post(self):
        self.client.force_login(self.volunteer)

        url = reverse(
            "cooling_points:archive_cooling_center",
            args=[self.center.id]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 405)

        self.center.refresh_from_db()

        self.assertFalse(self.center.is_archived)

class CoolingCenterPageLayoutTests(TestCase):

    def setUp(self):
        User = get_user_model()
        self.volunteer = User.objects.create_user(
            username="layout_volunteer", password="TestPass123!", role="volunteer"
        )
        self.admin_user = User.objects.create_user(
            username="layout_admin", password="TestPass123!", role="admin"
        )
        self.center = CoolingCenter.objects.create(
            name="Saddar Cooling Center",
            manager=self.volunteer,
            address="Saddar, Karachi",
            capacity=50,
            latitude=24.8607,
            longitude=67.0011,
        )

    def test_edit_page_can_archive_the_center(self):
        self.client.force_login(self.volunteer)
        response = self.client.get(
            reverse("cooling_points:edit_cooling_center", args=[self.center.id])
        )
        archive_url = reverse("cooling_points:archive_cooling_center", args=[self.center.id])
        self.assertContains(response, f'action="{archive_url}"')
        self.assertContains(response, 'form="archive-form"')

    def test_my_centers_shows_status_badges(self):
        self.client.force_login(self.volunteer)
        response = self.client.get(reverse("cooling_points:my_cooling_centers"))
        self.assertContains(response, "sc-badge--pending")
        self.assertContains(response, "sc-badge--closed")

    def test_empty_my_centers_offers_registration(self):
        self.center.delete()
        self.client.force_login(self.volunteer)
        response = self.client.get(reverse("cooling_points:my_cooling_centers"))
        self.assertContains(response, "No cooling centers yet")

    def test_empty_pending_list_says_so(self):
        self.center.approval_status = "approved"
        self.center.save(update_fields=["approval_status"])
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("cooling_points:pending_cooling_centers"))
        self.assertContains(response, "Nothing to review")

    def test_approve_message_shows_as_success_alert(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse("cooling_points:approve_cooling_center", args=[self.center.id]),
            follow=True,
        )
        self.assertContains(response, "alert alert-success")
