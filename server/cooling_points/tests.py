import json

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse, reverse_lazy
from django.utils import timezone

from core.test_utils import confirm_button, confirm_buttons

from .forms import CoolingCenterRegistrationForm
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
            "operating_hours": "9:00 am - 7:00 pm",
            "amenities": ["water", "shade"],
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

        response = self.client.post(url, {"reason": "Address is incomplete."}, follow=True)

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
            "operating_hours": "9:00 am - 7:00 pm",
            "amenities": ["water", "shade"],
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


class ReapprovalAfterEditTests(TestCase):
    """Editing the name, address or pin of an approved center sends it back to an admin."""

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.volunteer = User.objects.create_user(username="reapprove_volunteer", password="TestPass123!", role="volunteer")
        cls.admin_user = User.objects.create_user(username="reapprove_admin", password="TestPass123!", role="admin")

    def make_center(self, approval_status="approved"):
        # Only a decided center has a reason and date; a new pending one has neither.
        decision = {"approved": {"review_reason": "Looks good.", "reviewed_at": timezone.now()},
                    "rejected": {"review_reason": "Pin is in the sea.", "reviewed_at": timezone.now()}}
        return CoolingCenter.objects.create(
            name="Gulshan", manager=self.volunteer, address="Block 13-D, Karachi", capacity=40,
            operating_hours="9:00 am - 7:00 pm", amenities="Water",
            latitude="24.920700", longitude="67.092100",
            approval_status=approval_status, **decision.get(approval_status, {}),
        )

    def edit(self, center, **changes):
        data = {"name": "Gulshan", "address": "Block 13-D, Karachi", "capacity": 40,
                "operating_hours": "9:00 am - 7:00 pm", "amenities": ["water"],
                "latitude": "24.920700", "longitude": "67.092100"}
        data.update(changes)
        self.client.force_login(self.volunteer)
        response = self.client.post(reverse("cooling_points:edit_cooling_center", args=[center.id]), data, follow=True)
        center.refresh_from_db()
        return response

    def test_changing_hours_keeps_the_approval(self):
        center = self.make_center()
        response = self.edit(center, operating_hours="8:00 am - 8:00 pm")
        self.assertEqual(center.approval_status, "approved")
        self.assertContains(response, "Changes saved.")

    def test_changing_capacity_or_amenities_keeps_the_approval(self):
        for changes in ({"capacity": 60}, {"amenities": ["water", "fans"]}):
            with self.subTest(changes=changes):
                center = self.make_center()
                response = self.edit(center, **changes)
                self.assertEqual(center.approval_status, "approved")
                self.assertContains(response, "Changes saved.")

    def test_an_invalid_edit_changes_nothing(self):
        center = self.make_center()
        response = self.edit(center, latitude="30.000000")  # far outside Karachi
        self.assertContains(response, "The pin must be inside Karachi.")
        self.assertEqual((center.approval_status, str(center.latitude)), ("approved", "24.920700"))

    def test_reviewed_fields_are_name_address_and_pin(self):
        # Adding a field here sends every edit of it back to an admin; change this test on purpose.
        self.assertEqual(CoolingCenter.REVIEWED_FIELDS, ("name", "address", "latitude", "longitude"))

    def test_unchanged_amenities_are_not_counted_as_changed(self):
        center = self.make_center()
        data = {"name": "Gulshan", "address": "Block 13-D, Karachi", "capacity": 40,
                "operating_hours": "9:00 am - 7:00 pm", "amenities": ["water"],
                "latitude": "24.920700", "longitude": "67.092100"}
        self.assertNotIn("amenities", CoolingCenterRegistrationForm(data, instance=center).changed_data)

    def test_retyping_the_same_pin_keeps_the_approval(self):
        center = self.make_center()
        self.edit(center, latitude="24.9207", longitude="67.0921")
        self.assertEqual(center.approval_status, "approved")

    def test_moving_the_pin_sends_it_back_for_approval(self):
        center = self.make_center()
        response = self.edit(center, latitude="24.930000")
        self.assertEqual(center.approval_status, "pending")
        self.assertEqual(center.review_reason, "")
        self.assertIsNone(center.reviewed_at)
        self.assertContains(response, "is back with an admin for approval")
        self.assertNotIn(center, CoolingCenter.objects.public())

    def test_changing_the_name_or_address_sends_it_back(self):
        for field, value in (("name", "Gulshan Centre"), ("address", "New Road, Karachi")):
            with self.subTest(field=field):
                center = self.make_center()
                self.edit(center, **{field: value})
                self.assertEqual(center.approval_status, "pending")

    def test_editing_a_rejected_center_resubmits_it(self):
        center = self.make_center("rejected")
        response = self.edit(center, operating_hours="8:00 am - 8:00 pm")
        self.assertEqual(center.approval_status, "pending")
        self.assertNotContains(response, "approved again")
        self.assertContains(response, "Rejected before: Pin is in the sea.")

    def test_admin_queue_shows_the_old_rejection_reason(self):
        center = self.make_center("rejected")
        self.edit(center, operating_hours="8:00 am - 8:00 pm")
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("cooling_points:pending_cooling_centers"))
        self.assertContains(response, "<strong>Resubmitted.</strong> Rejected before: Pin is in the sea.", html=False)

    def test_editing_a_pending_center_keeps_it_pending(self):
        center = self.make_center("pending")
        response = self.edit(center, latitude="24.930000")
        self.assertEqual(center.approval_status, "pending")
        self.assertContains(response, "Changes saved.")

    def test_sent_back_center_is_in_the_admin_queue(self):
        center = self.make_center()
        self.edit(center, latitude="24.930000")
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("cooling_points:pending_cooling_centers"))
        self.assertContains(response, "Gulshan")

    def test_edit_page_warns_before_saving(self):
        self.client.force_login(self.volunteer)
        for status, text in (("approved", "sends this center back to an admin for approval"),
                             ("rejected", "sends this center back to an admin for another review")):
            with self.subTest(status=status):
                center = self.make_center(status)
                response = self.client.get(reverse("cooling_points:edit_cooling_center", args=[center.id]))
                self.assertContains(response, text)
        pending = self.make_center("pending")
        response = self.client.get(reverse("cooling_points:edit_cooling_center", args=[pending.id]))
        self.assertNotContains(response, "sends this center back")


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


class RegisterCenterFormTests(TestCase):
    """US-2.1: hours, amenity checkboxes, map pin inside Karachi, organization link."""

    def setUp(self):
        from accounts.models import Organization

        User = get_user_model()
        self.organization = Organization.objects.create(name="Edhi Foundation")
        self.volunteer = User.objects.create_user(
            username="form_volunteer", password="TestPass123!", role="volunteer",
            organization=self.organization,
        )
        self.client.force_login(self.volunteer)
        self.url = reverse("cooling_points:register_cooling_center")
        self.valid_data = {
            "name": "Gulshan Community Center",
            "address": "Block 13, Gulshan-e-Iqbal, Karachi",
            "capacity": 30,
            "operating_hours": "9:00 am - 7:00 pm",
            "amenities": ["water", "shade", "seating"],
            "latitude": "24.920700",
            "longitude": "67.092100",
        }

    def test_form_has_hours_amenities_and_map(self):
        response = self.client.get(self.url)

        self.assertContains(response, 'name="operating_hours"')
        self.assertContains(response, 'name="amenities" value=', count=6)
        for label in ("Water", "Shade", "Seating", "Fans", "Washroom", "First aid"):
            self.assertContains(response, label)
        self.assertContains(response, 'id="center-map"')
        self.assertContains(response, "leaflet@1.9.4/dist/leaflet.js")
        self.assertContains(response, "cooling_points/js/pin_picker.js")

    def test_submission_saves_hours_amenities_and_organization_as_pending(self):
        self.client.post(self.url, self.valid_data)

        center = CoolingCenter.objects.get()
        self.assertEqual(center.operating_hours, "9:00 am - 7:00 pm")
        self.assertEqual(center.amenities, "Water, Shade, Seating")
        self.assertEqual(center.organization, self.organization)
        self.assertEqual(center.approval_status, "pending")

    def test_hours_are_required(self):
        response = self.client.post(self.url, {**self.valid_data, "operating_hours": ""})

        self.assertEqual(set(response.context["form"].errors), {"operating_hours"})
        self.assertEqual(CoolingCenter.objects.count(), 0)

    def test_pin_outside_karachi_is_rejected(self):
        for lat, lng in (("31.520400", "74.358700"), ("24.700000", "67.000000"), ("24.900000", "67.700000")):
            with self.subTest(lat=lat, lng=lng):
                response = self.client.post(self.url, {**self.valid_data, "latitude": lat, "longitude": lng})

                self.assertContains(response, "The pin must be inside Karachi.")
        self.assertEqual(CoolingCenter.objects.count(), 0)

    def test_karachi_check_also_applies_outside_the_form(self):
        from django.core.exceptions import ValidationError

        center = CoolingCenter(
            name="Lahore", manager=self.volunteer, address="Lahore", capacity=10,
            latitude=31.5204, longitude=74.3587,
        )
        with self.assertRaises(ValidationError):
            center.full_clean()  # what Django admin runs before saving

    def test_missing_capacity_shows_an_error_instead_of_crashing(self):
        response = self.client.post(self.url, {**self.valid_data, "capacity": ""})

        self.assertEqual(response.status_code, 200)
        self.assertIn("capacity", response.context["form"].errors)

    def test_volunteer_without_an_organization_can_still_register(self):
        self.volunteer.organization = None
        self.volunteer.save()

        self.client.post(self.url, self.valid_data)

        self.assertIsNone(CoolingCenter.objects.get().organization)

    def test_edit_page_ticks_saved_amenities(self):
        center = CoolingCenter.objects.create(
            name="Old Center", manager=self.volunteer, address="Saddar, Karachi", capacity=20,
            latitude=24.8607, longitude=67.0011, amenities="water, fans",  # typed before checkboxes existed
        )

        response = self.client.get(reverse("cooling_points:edit_cooling_center", args=[center.id]))

        form = response.context["form"]
        self.assertEqual(form.initial["amenities"], ["water", "fans"])
        self.assertContains(response, 'value="water" class="form-check-input" id="id_amenities_0" checked')


class VerificationDecisionTests(TestCase):
    """US-2.2: reason field, approved-only rule, and the organization hearing about decisions."""

    def setUp(self):
        from accounts.models import Organization

        User = get_user_model()
        self.org = Organization.objects.create(name="Edhi Foundation")
        other_org = Organization.objects.create(name="Chhipa Welfare")
        self.admin_user = User.objects.create_user(username="decide_admin", password="TestPass123!", role="admin")
        self.volunteer = User.objects.create_user(
            username="decide_vol", password="TestPass123!", role="volunteer", organization=self.org
        )
        self.teammate = User.objects.create_user(
            username="decide_teammate", password="TestPass123!", role="volunteer", organization=self.org
        )
        self.outsider = User.objects.create_user(
            username="decide_outsider", password="TestPass123!", role="volunteer", organization=other_org
        )
        self.center = CoolingCenter.objects.create(
            name="Edhi Point Saddar", manager=self.volunteer, organization=self.org,
            address="Saddar, Karachi", capacity=40, latitude=24.8607, longitude=67.0011,
        )
        self.approve_url = reverse("cooling_points:approve_cooling_center", args=[self.center.id])
        self.reject_url = reverse("cooling_points:reject_cooling_center", args=[self.center.id])

    def decide(self, url, reason=""):
        self.client.force_login(self.admin_user)
        response = self.client.post(url, {"reason": reason}, follow=True)
        self.center.refresh_from_db()
        return response

    def home_for(self, user):
        self.client.force_login(user)
        return self.client.get(reverse("home"))

    def test_queue_has_a_reason_box_and_shows_the_organization(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(reverse("cooling_points:pending_cooling_centers"))

        self.assertContains(response, 'name="reason"')
        self.assertContains(response, f'formaction="{self.reject_url}"')
        self.assertContains(response, "Edhi Foundation")
        self.assertContains(response, "Pending verification")

    def test_approve_keeps_an_optional_reason_and_the_time(self):
        self.decide(self.approve_url, "Checked by phone.")

        self.assertEqual(self.center.approval_status, "approved")
        self.assertEqual(self.center.review_reason, "Checked by phone.")
        self.assertIsNotNone(self.center.reviewed_at)

    def test_approve_without_a_reason_is_fine(self):
        self.decide(self.approve_url)

        self.assertEqual(self.center.approval_status, "approved")

    def test_reject_needs_a_reason(self):
        response = self.decide(self.reject_url, "   ")

        self.assertContains(response, "Give a reason for rejecting Edhi Point Saddar.")
        self.assertEqual(self.center.approval_status, "pending")
        self.assertIsNone(self.center.reviewed_at)

    def test_reject_keeps_the_reason(self):
        self.decide(self.reject_url, "Address is incomplete.")

        self.assertEqual(self.center.approval_status, "rejected")
        self.assertEqual(self.center.review_reason, "Address is incomplete.")

    def test_only_approved_unarchived_centers_are_public(self):
        def make(name, **fields):
            return CoolingCenter.objects.create(
                name=name, manager=self.volunteer, address="Karachi", capacity=10,
                latitude=24.86, longitude=67.0, **fields,
            )
        approved = make("Approved", approval_status="approved")
        make("Rejected", approval_status="rejected")
        make("Archived", approval_status="approved", is_archived=True)

        self.assertEqual(list(CoolingCenter.objects.public()), [approved])  # self.center is still pending

    def test_volunteer_is_told_on_their_home_page(self):
        self.decide(self.reject_url, "Address is incomplete.")

        response = self.home_for(self.volunteer)

        self.assertContains(response, "Recent decisions")
        self.assertContains(response, "was rejected: Address is incomplete.")

    def test_the_whole_organization_is_told(self):
        self.decide(self.approve_url)

        response = self.home_for(self.teammate)

        self.assertContains(response, "<strong>Edhi Point Saddar</strong> was approved")

    def test_other_organizations_are_not_told(self):
        self.decide(self.approve_url)

        response = self.home_for(self.outsider)

        self.assertNotContains(response, "Edhi Point Saddar")

    def test_decisions_older_than_a_week_drop_off(self):
        from datetime import timedelta
        from django.utils import timezone

        self.decide(self.approve_url)
        CoolingCenter.objects.filter(pk=self.center.pk).update(reviewed_at=timezone.now() - timedelta(days=8))

        self.assertNotContains(self.home_for(self.volunteer), "Recent decisions")

    def test_my_centers_shows_the_rejection_reason(self):
        self.decide(self.reject_url, "Address is incomplete.")
        self.client.force_login(self.volunteer)

        response = self.client.get(reverse("cooling_points:my_cooling_centers"))

        self.assertContains(response, "Address is incomplete.")


class AdminCannotDeleteCentersTests(TestCase):
    """US-2.3: Django admin archives centers like everyone else; it can't delete them."""

    def setUp(self):
        User = get_user_model()
        self.superuser = User.objects.create_superuser(username="site_admin", password="TestPass123!")
        self.center = CoolingCenter.objects.create(
            name="Saddar Cooling Center", manager=self.superuser, address="Saddar, Karachi",
            capacity=50, latitude=24.8607, longitude=67.0011,
        )
        self.client.force_login(self.superuser)

    def test_delete_page_is_refused(self):
        response = self.client.post(
            reverse("admin:cooling_points_coolingcenter_delete", args=[self.center.id]), {"post": "yes"}
        )

        self.assertEqual(response.status_code, 403)
        self.assertTrue(CoolingCenter.objects.filter(pk=self.center.pk).exists())

    def test_list_has_no_delete_action(self):
        response = self.client.get(reverse("admin:cooling_points_coolingcenter_changelist"))

        self.assertNotContains(response, "delete_selected")


class NearbyCentersTests(TestCase):
    """US-2.6: anyone can find approved centers near them, on a map and in a list."""

    url = reverse_lazy("cooling_points:nearby_cooling_centers")

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.volunteer = User.objects.create_user(username="nearby_volunteer", password="TestPass123!", role="volunteer")
        cls.worker = User.objects.create_user(username="nearby_worker", password="TestPass123!", role="worker")

    def make_center(self, name, latitude, longitude, **extra):
        values = {
            "manager": self.volunteer, "address": "Karachi", "capacity": 30,
            "operating_hours": "9:00 am - 7:00 pm", "amenities": "Water, Shade",
            "approval_status": "approved", "status": "open",
        }
        values.update(extra)
        return CoolingCenter.objects.create(name=name, latitude=latitude, longitude=longitude, **values)

    def listed_names(self, response):
        return [center.name for center in response.context["centers"]]

    # Who can open it
    def test_guests_can_open_the_page(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_workers_can_open_the_page(self):
        self.client.force_login(self.worker)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    # US-2.2 and US-2.3: only public centers appear
    def test_only_approved_unarchived_centers_are_listed(self):
        self.make_center("Approved", 24.86, 67.01)
        self.make_center("Pending", 24.86, 67.01, approval_status="pending")
        self.make_center("Rejected", 24.86, 67.01, approval_status="rejected")
        self.make_center("Archived", 24.86, 67.01, is_archived=True)
        response = self.client.get(self.url)
        self.assertEqual(self.listed_names(response), ["Approved"])
        self.assertNotContains(response, "Pending")
        self.assertNotContains(response, "Archived")

    # Card item 1: map and list sorted by distance
    def test_centers_are_sorted_by_distance_from_the_pin(self):
        self.make_center("Saddar", 24.8607, 67.0284)
        self.make_center("Gulshan", 24.9207, 67.0921)
        response = self.client.get(self.url, {"lat": "24.92", "lng": "67.09"})
        self.assertEqual(self.listed_names(response), ["Gulshan", "Saddar"])
        self.assertContains(response, "Closest to your pin first")

    def test_without_a_pin_distances_are_from_central_karachi(self):
        self.make_center("Gulshan", 24.9207, 67.0921)
        self.make_center("Saddar", 24.8607, 67.0284)
        response = self.client.get(self.url)
        self.assertEqual(self.listed_names(response), ["Saddar", "Gulshan"])
        self.assertContains(response, "Distances are from central Karachi")

    def test_a_bad_or_outside_karachi_pin_falls_back_to_central_karachi(self):
        for params in ({"lat": "abc", "lng": "67.0"}, {"lat": "10", "lng": "10"}, {"lat": "24.9"}):
            response = self.client.get(self.url, params)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "Distances are from central Karachi")

    def test_only_the_nearest_20_are_listed(self):
        for number in range(21):
            self.make_center(f"Center {number}", 24.86 + number * 0.01, 67.01)
        response = self.client.get(self.url, {"lat": "24.86", "lng": "67.01"})
        self.assertEqual(len(response.context["centers"]), 20)
        self.assertNotIn("Center 20", self.listed_names(response))

    def test_page_has_the_map_and_location_button(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'id="nearby-map"')
        self.assertContains(response, 'id="use-my-location"')
        self.assertContains(response, "cooling_points/js/nearby_map.js")

    # Card item 2: status, amenities and hours
    def test_each_center_shows_status_amenities_hours_and_distance(self):
        self.make_center("Al-Noor", 24.871, 66.999, status="full",
                         amenities="Shade, Water", operating_hours="8:00 am - 8:00 pm")
        response = self.client.get(self.url, {"lat": "24.871", "lng": "66.999"})
        self.assertContains(response, "sc-badge--full")
        self.assertContains(response, "Shade, Water")
        self.assertContains(response, "8:00 am - 8:00 pm")
        self.assertContains(response, "0.0 km away")

    def test_no_centers_says_so(self):
        self.assertContains(self.client.get(self.url), "No cooling centers yet")

    # Links to the page
    def test_signed_in_sidebar_links_here(self):
        self.client.force_login(self.volunteer)
        self.assertContains(self.client.get(reverse("home")), f'href="{self.url}"')

    def test_worker_and_guest_home_pages_link_here(self):
        self.assertContains(self.client.get(reverse("home")), "Find a cooling center")
        self.client.force_login(self.worker)
        self.assertContains(self.client.get(reverse("home")), "Find water and shade close to you")


class LiveStatusTests(TestCase):
    """US-2.4: volunteers set Open / Full / Closed and people inside; workers see it live."""

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.volunteer = User.objects.create_user(username="live_volunteer", password="TestPass123!", role="volunteer")
        cls.other = User.objects.create_user(username="live_other", password="TestPass123!", role="volunteer")
        cls.worker = User.objects.create_user(username="live_worker", password="TestPass123!", role="worker")

    def setUp(self):
        self.center = self.make_center("Gulshan", capacity=3)
        self.url = reverse("cooling_points:update_live_status", args=[self.center.id])

    def make_center(self, name, manager=None, **extra):
        values = {"manager": manager or self.volunteer, "address": "Karachi", "capacity": 30,
                  "latitude": 24.92, "longitude": 67.09, "approval_status": "approved", "status": "open"}
        values.update(extra)
        return CoolingCenter.objects.create(name=name, **values)

    def post(self, data, user=None):
        self.client.force_login(user or self.volunteer)
        response = self.client.post(self.url, data, follow=True)
        self.center.refresh_from_db()
        return response

    # Changing status and people inside
    def test_volunteer_can_change_status(self):
        response = self.post({"status": "closed"})
        self.assertEqual(self.center.status, "closed")
        self.assertContains(response, "Gulshan: Closed, 0 of 3 people inside.")

    def test_plus_and_minus_change_people_inside(self):
        self.post({"change": "1"})
        self.post({"change": "1"})
        self.post({"change": "-1"})
        self.assertEqual(self.center.current_occupancy, 1)

    def test_reaching_capacity_switches_open_to_full(self):
        self.post({"occupancy": "3"})
        self.assertEqual(self.center.status, "full")

    def test_a_status_chosen_at_capacity_is_kept(self):
        self.post({"status": "closed", "occupancy": "3"})
        self.assertEqual(self.center.status, "closed")

    # Card item 2: occupancy can't exceed capacity
    def test_people_inside_stay_between_zero_and_capacity(self):
        response = self.post({"change": "-1"})
        self.assertContains(response, "People inside must be between 0 and 3.")
        self.post({"occupancy": "4"})
        self.assertEqual(self.center.current_occupancy, 0)

    def test_a_non_number_shows_an_error(self):
        self.assertContains(self.post({"occupancy": "abc"}), "Enter the number of people as a whole number.")

    def test_an_unknown_status_is_rejected(self):
        self.assertContains(self.post({"status": "party"}), "Choose Open, Full or Closed.")
        self.assertEqual(self.center.status, "open")

    # Who can change it
    def test_another_volunteers_center_is_not_found(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.url, {"status": "closed"}).status_code, 404)

    def test_workers_get_403(self):
        self.client.force_login(self.worker)
        self.assertEqual(self.client.post(self.url, {"status": "closed"}).status_code, 403)

    def test_status_change_requires_post(self):
        self.client.force_login(self.volunteer)
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_archived_center_cannot_be_changed(self):
        self.center.is_archived = True
        self.center.save()
        self.client.force_login(self.volunteer)
        self.assertEqual(self.client.post(self.url, {"status": "closed"}).status_code, 404)

    # Card item 3: Full and Closed centers are excluded from dispatch
    def test_only_open_centers_with_room_are_available_for_dispatch(self):
        self.make_center("Full", status="full")
        self.make_center("Closed", status="closed")
        self.make_center("Open but at capacity", capacity=5, current_occupancy=5)
        self.make_center("Pending", approval_status="pending")
        self.make_center("Archived", is_archived=True)
        names = set(CoolingCenter.objects.available_for_dispatch().values_list("name", flat=True))
        self.assertEqual(names, {"Gulshan"})

    # Card item 1: the public map picks the change up
    def test_nearby_data_returns_the_live_status(self):
        self.post({"status": "full", "occupancy": "2"})
        data = self.client.get(reverse("cooling_points:nearby_centers_data")).json()
        self.assertEqual(data["centers"], [{"id": self.center.id, "status": "full",
                                            "status_label": "Full", "occupancy": 2, "capacity": 3}])

    def test_nearby_page_refreshes_itself_and_shows_people_inside(self):
        response = self.client.get(reverse("cooling_points:nearby_cooling_centers"))
        self.assertContains(response, f'data-refresh-url="{reverse("cooling_points:nearby_centers_data")}"')
        self.assertContains(response, f'data-center-id="{self.center.id}"')
        self.assertContains(response, "0 of 3</span> people inside")

    # Review on #27: Full reopens, and only approved centers can be changed
    def test_plus_to_capacity_switches_to_full(self):
        for _ in range(3):
            self.post({"change": "1"})
        self.assertEqual((self.center.current_occupancy, self.center.status), (3, "full"))

    def test_minus_from_full_at_capacity_reopens(self):
        for _ in range(3):
            self.post({"change": "1"})
        response = self.post({"change": "-1"})
        self.assertEqual((self.center.current_occupancy, self.center.status), (2, "open"))
        self.assertContains(response, "Gulshan: Open, 2 of 3 people inside.")

    def test_full_chosen_below_capacity_stays_full(self):
        self.post({"status": "full", "occupancy": "2"})
        self.post({"change": "-1"})
        self.assertEqual((self.center.current_occupancy, self.center.status), (1, "full"))

    def test_pending_and_rejected_centers_cannot_be_changed(self):
        self.client.force_login(self.volunteer)
        for approval in ("pending", "rejected"):
            center = self.make_center(approval.title(), approval_status=approval, status="closed")
            url = reverse("cooling_points:update_live_status", args=[center.id])
            self.assertEqual(self.client.post(url, {"status": "open"}).status_code, 404)
            center.refresh_from_db()
            self.assertEqual(center.status, "closed")

    def test_my_centers_hides_controls_until_approved(self):
        pending = self.make_center("Pending", approval_status="pending", status="closed")
        self.client.force_login(self.volunteer)
        response = self.client.get(reverse("cooling_points:my_cooling_centers"))
        pending_url = reverse("cooling_points:update_live_status", args=[pending.id])
        self.assertNotContains(response, f'action="{pending_url}"')
        self.assertContains(response, "Available once approved", count=1)

    def test_empty_nearby_page_still_refreshes(self):
        CoolingCenter.objects.all().delete()
        response = self.client.get(reverse("cooling_points:nearby_cooling_centers"))
        self.assertContains(response, "No cooling centers yet")
        self.assertContains(response, f'id="nearby-list" data-refresh-url="{reverse("cooling_points:nearby_centers_data")}"')

    def test_my_centers_has_status_buttons_and_counter(self):
        self.client.force_login(self.volunteer)
        response = self.client.get(reverse("cooling_points:my_cooling_centers"))
        self.assertContains(response, f'action="{self.url}"')
        self.assertContains(response, 'name="status" value="closed"')
        self.assertContains(response, 'name="change" value="1"')


class LowSuppliesTests(TestCase):
    """US-2.5: volunteers flag amenities that are running low; the listing marks them."""

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.volunteer = User.objects.create_user(username="low_volunteer", password="TestPass123!", role="volunteer")
        cls.other = User.objects.create_user(username="low_other", password="TestPass123!", role="volunteer")
        cls.worker = User.objects.create_user(username="low_worker", password="TestPass123!", role="worker")

    def setUp(self):
        self.center = CoolingCenter.objects.create(
            name="Edhi Point", manager=self.volunteer, address="Saddar", capacity=30,
            latitude=24.86, longitude=67.03, approval_status="approved", status="open",
            amenities="Water, Seating, First aid",
        )
        self.url = reverse("cooling_points:update_low_supplies", args=[self.center.id])

    def flag(self, *keys):
        self.client.force_login(self.volunteer)
        response = self.client.post(self.url, {"low_supplies": list(keys)}, follow=True)
        self.center.refresh_from_db()
        return response

    def test_volunteer_can_flag_and_clear_low_supplies(self):
        response = self.flag("water", "first_aid")
        self.assertEqual(self.center.low_supplies, "Water, First aid")
        self.assertContains(response, "Edhi Point: running low on Water, First aid.")
        response = self.flag()
        self.assertEqual(self.center.low_supplies, "")
        self.assertContains(response, "Edhi Point: no supplies running low.")

    def test_only_amenities_the_center_offers_can_be_flagged(self):
        self.flag("water", "fans")
        self.assertEqual(self.center.low_supply_keys(), {"water"})

    def test_only_the_owner_can_flag_and_only_by_post(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.url, {"low_supplies": ["water"]}).status_code, 404)
        self.client.force_login(self.worker)
        self.assertEqual(self.client.post(self.url, {"low_supplies": ["water"]}).status_code, 403)
        self.client.force_login(self.volunteer)
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_my_centers_offers_the_centers_own_amenities(self):
        self.client.force_login(self.volunteer)
        response = self.client.get(reverse("cooling_points:my_cooling_centers"))
        self.assertContains(response, f'action="{self.url}"')
        self.assertContains(response, 'value="water"')
        self.assertNotContains(response, 'name="low_supplies" value="fans"')

    def test_my_centers_shows_what_is_flagged(self):
        response = self.flag("water")
        self.assertContains(response, "Running low: <strong>Water</strong>", html=False)

    def test_nearby_listing_marks_low_supplies_unavailable(self):
        self.flag("water")
        response = self.client.get(reverse("cooling_points:nearby_cooling_centers"))
        self.assertContains(response, '<s>Water</s> <span class="text-danger">(running low)</span>, Seating, First aid')

    def edit_amenities(self, *keys):
        self.client.force_login(self.volunteer)
        response = self.client.post(reverse("cooling_points:edit_cooling_center", args=[self.center.id]), {
            "name": "Edhi Point", "address": "Saddar", "capacity": 30, "operating_hours": "9:00 am - 7:00 pm",
            "amenities": list(keys), "latitude": "24.860000", "longitude": "67.030000",
        })
        self.assertEqual(response.status_code, 302)  # saved
        self.center.refresh_from_db()

    def test_removing_an_amenity_clears_its_flag(self):
        self.flag("water", "first_aid")
        self.edit_amenities("seating", "first_aid")
        self.assertEqual(self.center.low_supplies, "First aid")
        self.assertEqual(self.center.low_supply_keys(), {"first_aid"})

    def test_adding_the_amenity_back_does_not_bring_the_flag_back(self):
        self.flag("water")
        self.edit_amenities("seating", "first_aid")
        self.edit_amenities("water", "seating", "first_aid")
        self.assertEqual(self.center.low_supply_keys(), set())

    def test_a_stale_flag_is_ignored_even_before_an_edit(self):
        # e.g. saved before this fix: flagged Water, then Water was removed.
        CoolingCenter.objects.filter(pk=self.center.pk).update(amenities="Seating", low_supplies="Water")
        self.center.refresh_from_db()
        self.assertEqual(self.center.low_supply_keys(), set())

    def test_only_approved_centers_can_flag(self):
        self.client.force_login(self.volunteer)
        for status in ("pending", "rejected"):
            with self.subTest(status=status):
                CoolingCenter.objects.filter(pk=self.center.pk).update(approval_status=status)
                self.assertEqual(self.client.post(self.url, {"low_supplies": ["water"]}).status_code, 404)
                response = self.client.get(reverse("cooling_points:my_cooling_centers"))
                self.assertNotContains(response, f'action="{self.url}"')


class CenterConfirmationTests(TestCase):
    """Archive, Closed, Save changes, Approve and Reject ask "Are you sure?" first."""

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.volunteer = User.objects.create_user(username="confirm_volunteer", password="TestPass123!", role="volunteer")
        cls.admin_user = User.objects.create_user(username="confirm_admin", password="TestPass123!", role="admin")

    def make_center(self, approval_status="approved", **extra):
        values = {
            "name": "Gulshan", "manager": self.volunteer, "address": "Block 13-D, Karachi", "capacity": 40,
            "operating_hours": "9:00 am - 7:00 pm", "amenities": "Water",
            "latitude": "24.920700", "longitude": "67.092100",
            "approval_status": approval_status, "status": "open",
        }
        values.update(extra)
        return CoolingCenter.objects.create(**values)

    def my_centers(self):
        self.client.force_login(self.volunteer)
        return self.client.get(reverse("cooling_points:my_cooling_centers"))

    def edit_page(self, center):
        self.client.force_login(self.volunteer)
        return self.client.get(reverse("cooling_points:edit_cooling_center", args=[center.id]))

    def test_archive_asks_first_on_my_centers_and_the_edit_page(self):
        center = self.make_center()
        for response in (self.my_centers(), self.edit_page(center)):
            button = confirm_button(response, "Archive Gulshan?")
            self.assertIn("won't get emergency requests", button["data-confirm-body"])
            self.assertEqual(button["data-confirm-ok"], "Archive center")
            self.assertIn("data-confirm-danger", button)

    def test_closing_asks_but_open_and_full_do_not(self):
        self.make_center()
        asking = [b["value"] for b in confirm_buttons(self.my_centers()) if b.get("name") == "status"]
        self.assertEqual(asking, ["closed"])

    def test_a_closed_center_is_not_asked_again(self):
        self.make_center(status="closed")
        self.assertNotIn("Close Gulshan?", [b["data-confirm"] for b in confirm_buttons(self.my_centers())])

    def test_save_warns_when_an_approved_center_goes_back_for_approval(self):
        response = self.edit_page(self.make_center())
        button = confirm_button(response, "Save changes to Gulshan?")
        self.assertEqual(button["data-confirm-body"], "Workers will see the new details.")
        self.assertIn("an admin must approve this center again", button["data-confirm-changed-body"])
        saved = json.loads(button["data-confirm-saved"])
        self.assertEqual(saved, {"#id_name": "Gulshan", "#id_address": "Block 13-D, Karachi",
                                 "#id_latitude": "24.920700", "#id_longitude": "67.092100"})
        for selector in saved:  # the fields it compares really exist on the page
            self.assertContains(response, f'id="{selector[1:]}"')

    def test_saved_values_stay_the_saved_ones_after_a_failed_save(self):
        center = self.make_center()
        self.client.force_login(self.volunteer)
        response = self.client.post(reverse("cooling_points:edit_cooling_center", args=[center.id]), {
            "name": "Gulshan", "address": "Block 13-D, Karachi", "capacity": 40, "operating_hours": "",
            "amenities": ["water"], "latitude": "24.930000", "longitude": "67.092100",
        })
        self.assertEqual(response.status_code, 200)  # invalid: hours are required
        saved = json.loads(confirm_button(response, "Save changes to Gulshan?")["data-confirm-saved"])
        self.assertEqual(saved["#id_latitude"], "24.920700")

    def test_save_message_for_pending_and_rejected_centers(self):
        for status, body in (("pending", "It stays pending until an admin approves it."),
                             ("rejected", "It goes back to an admin for another review.")):
            with self.subTest(status=status):
                center = self.make_center(approval_status=status, name=f"Center {status}")
                button = confirm_button(self.edit_page(center), f"Save changes to Center {status}?")
                self.assertEqual(button["data-confirm-body"], body)
                self.assertNotIn("data-confirm-saved", button)

    def test_quotes_and_tags_in_names_are_safe(self):
        name = 'Ali\'s "Shade" <b>Hall</b>'
        response = self.edit_page(self.make_center(name=name))
        button = confirm_button(response, f"Save changes to {name}?")
        self.assertEqual(json.loads(button["data-confirm-saved"])["#id_name"], name)
        self.assertNotContains(response, "<b>Hall</b>", html=False)

    def test_approve_and_reject_ask_first_and_reject_needs_a_reason(self):
        center = self.make_center(approval_status="pending")
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("cooling_points:pending_cooling_centers"))
        approve = confirm_button(response, "Approve Gulshan?")
        reject = confirm_button(response, "Reject Gulshan?")
        self.assertEqual(approve["data-confirm-ok"], "Approve center")
        self.assertNotIn("data-confirm-danger", approve)
        self.assertIn("data-confirm-danger", reject)
        self.assertEqual(reject["data-confirm-needs"], f"#reason-{center.id}")
        self.assertContains(response, f'id="reason-{center.id}"')
        self.assertIn("Give a reason", reject["data-confirm-needs-message"])
