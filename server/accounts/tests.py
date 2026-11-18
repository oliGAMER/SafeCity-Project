import re
from datetime import datetime, timedelta
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import PasswordResetTokenGenerator, default_token_generator
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from .models import Organization
from .phone import normalize_phone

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
            "full_name": "Muhammad Ali Raza",
            "email": "Ali.Raza@Example.com",
            "phone": "0300 1234567",
            "role": "worker",
            "password1": "Str0ng-Test-Pass!",
            "password2": "Str0ng-Test-Pass!",
        }

    def test_register_page_links_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("accounts:login"))

    def test_form_has_the_card_fields(self):
        response = self.client.get(self.url)

        for name in ("full_name", "email", "phone", "password1", "password2", "organization_name"):
            self.assertContains(response, f'name="{name}"')
        self.assertNotContains(response, 'name="username"')
        self.assertContains(response, 'type="radio"', count=2)
        self.assertContains(response, "Outdoor worker")
        self.assertContains(response, "Cooling center volunteer")

    def test_worker_can_register_and_is_told_to_log_in(self):
        response = self.client.post(self.url, self.valid_data, follow=True)

        self.assertRedirects(response, reverse("accounts:login"))
        self.assertContains(response, "Account created. Log in to continue.")
        user = User.objects.get(email="ali.raza@example.com")
        self.assertEqual(user.username, "ali.raza@example.com")
        self.assertEqual(user.get_full_name(), "Muhammad Ali Raza")
        self.assertEqual(user.phone, "03001234567")
        self.assertEqual(user.role, "worker")
        self.assertIsNone(user.organization)

    def test_can_sign_up_with_only_a_phone(self):
        data = {**self.valid_data, "email": ""}

        self.client.post(self.url, data)

        user = User.objects.get()
        self.assertEqual(user.username, "03001234567")
        self.assertEqual(user.email, "")

    def test_can_sign_up_with_only_an_email(self):
        data = {**self.valid_data, "phone": ""}

        self.client.post(self.url, data)

        user = User.objects.get()
        self.assertEqual(user.username, "ali.raza@example.com")
        self.assertEqual(user.phone, "")

    def test_phone_or_email_is_required(self):
        data = {**self.valid_data, "email": "", "phone": ""}

        response = self.client.post(self.url, data)

        self.assertContains(response, "Give a phone number or an email so you can log in.")
        self.assertEqual(User.objects.count(), 0)

    def test_same_phone_cannot_register_twice(self):
        self.client.post(self.url, self.valid_data)
        data = {**self.valid_data, "email": "someone.else@example.com", "phone": "+92 300 1234567"}

        response = self.client.post(self.url, data)

        self.assertContains(response, "An account with this phone number already exists.")
        self.assertEqual(User.objects.count(), 1)

    def test_volunteer_must_name_their_organization(self):
        data = {**self.valid_data, "role": "volunteer", "organization_name": ""}

        response = self.client.post(self.url, data)

        self.assertContains(response, "Enter the name of the organization that runs your center.")
        self.assertEqual(User.objects.count(), 0)
        self.assertEqual(Organization.objects.count(), 0)

    def test_volunteer_organization_starts_pending(self):
        data = {**self.valid_data, "role": "volunteer", "organization_name": "Edhi Foundation"}

        response = self.client.post(self.url, data, follow=True)

        user = User.objects.get()
        self.assertEqual(user.organization.name, "Edhi Foundation")
        self.assertEqual(user.organization.verification_status, "pending")
        self.assertEqual(user.organization.contact_info, "03001234567")
        self.assertContains(response, "Edhi Foundation is pending verification")

    def test_each_volunteer_gets_their_own_organization(self):
        first = {**self.valid_data, "role": "volunteer", "organization_name": "Edhi Foundation"}
        second = {
            **first,
            "email": "second@example.com",
            "phone": "03111234567",
        }

        self.client.post(self.url, first)
        self.client.post(self.url, second)

        self.assertEqual(Organization.objects.filter(name="Edhi Foundation").count(), 2)

    def test_worker_does_not_get_an_organization(self):
        data = {**self.valid_data, "organization_name": "Edhi Foundation"}

        self.client.post(self.url, data)

        self.assertIsNone(User.objects.get().organization)
        self.assertEqual(Organization.objects.count(), 0)

    def test_volunteer_can_register(self):
        data = {**self.valid_data, "role": "volunteer", "organization_name": "Edhi Foundation"}

        self.client.post(self.url, data)

        self.assertEqual(User.objects.get(email="ali.raza@example.com").role, "volunteer")

    def test_nobody_can_self_register_as_admin(self):
        data = {**self.valid_data, "role": "admin"}

        response = self.client.post(self.url, data)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email="ali.raza@example.com").exists())

    def test_name_is_required(self):
        data = {**self.valid_data, "full_name": ""}

        response = self.client.post(self.url, data)

        self.assertEqual(set(response.context["form"].errors), {"full_name"})
        self.assertEqual(User.objects.count(), 0)

    def test_same_email_cannot_register_twice(self):
        self.client.post(self.url, self.valid_data)
        data = {**self.valid_data, "email": "ALI.RAZA@example.com"}

        response = self.client.post(self.url, data)

        self.assertContains(response, "An account with this email already exists.")
        self.assertEqual(User.objects.count(), 1)

    def test_phone_must_be_a_pakistani_mobile(self):
        data = {**self.valid_data, "phone": "12345"}

        response = self.client.post(self.url, data)

        self.assertContains(response, "Enter a Pakistani mobile number")
        self.assertEqual(User.objects.count(), 0)

    def test_phone_with_country_code_is_stored_as_03(self):
        data = {**self.valid_data, "phone": "+92 300-1234567"}

        self.client.post(self.url, data)

        self.assertEqual(User.objects.get().phone, "03001234567")

    def test_new_user_can_log_in_with_their_email(self):
        self.client.post(self.url, self.valid_data)

        response = self.client.post(
            reverse("accounts:login"),
            {"username": "Ali.Raza@Example.com", "password": "Str0ng-Test-Pass!"},
        )

        self.assertRedirects(response, reverse("home"))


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
            reverse("admin:accounts_organization_changelist"),
            reverse("admin:accounts_organization_add"),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_user_change_page_shows_role(self):
        response = self.client.get(
            reverse("admin:accounts_user_change", args=[self.superuser.pk])
        )

        self.assertContains(response, 'name="role"')


class PhoneNumberTests(TestCase):

    def test_common_ways_of_writing_a_number_are_accepted(self):
        for typed in ("03001234567", "0300 1234567", "0300-1234567", "+92 300 1234567", "923001234567", "00923001234567"):
            with self.subTest(typed=typed):
                self.assertEqual(normalize_phone(typed), "03001234567")

    def test_non_mobile_numbers_are_rejected(self):
        for typed in ("", "12345", "021 1234567", "0300123456", "04001234567", "ali@example.com"):
            with self.subTest(typed=typed):
                self.assertIsNone(normalize_phone(typed))


class EmailOrPhoneLoginTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="ali.raza@example.com",
            email="ali.raza@example.com",
            phone="03001234567",
            password="TestPass123!",
        )
        self.url = reverse("accounts:login")

    def log_in_as(self, login, password="TestPass123!"):
        return self.client.post(self.url, {"username": login, "password": password})

    def test_login_page_asks_for_email_or_phone(self):
        self.assertContains(self.client.get(self.url), "Email or phone number")

    def test_log_in_with_phone_written_any_way(self):
        for login in ("03001234567", "0300 1234567", "+92 300 1234567"):
            with self.subTest(login=login):
                self.client.logout()
                self.assertRedirects(self.log_in_as(login), reverse("home"))

    def test_log_in_with_email_in_any_case(self):
        self.assertRedirects(self.log_in_as("Ali.Raza@Example.COM"), reverse("home"))

    def test_wrong_password_shows_a_clear_message(self):
        response = self.log_in_as("03001234567", password="wrong-password")

        self.assertContains(response, "That email or phone number and password don&#x27;t match.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_inactive_account_cannot_log_in(self):
        self.user.is_active = False
        self.user.save()

        self.log_in_as("03001234567")

        self.assertNotIn("_auth_user_id", self.client.session)

    def test_django_admin_login_still_takes_a_username(self):
        User.objects.create_superuser(username="site_admin", password="TestPass123!")

        response = self.client.post(
            reverse("admin:login"),
            {"username": "site_admin", "password": "TestPass123!", "next": reverse("admin:index")},
        )

        self.assertRedirects(response, reverse("admin:index"))


class OrganizationTests(TestCase):

    def setUp(self):
        self.organization = Organization.objects.create(name="Edhi Foundation")
        self.volunteer = User.objects.create_user(
            username="vol@example.com",
            password="TestPass123!",
            role="volunteer",
            organization=self.organization,
        )

    def test_organization_lists_its_members(self):
        self.assertEqual(list(self.organization.members.all()), [self.volunteer])

    def test_volunteer_sees_pending_notice_on_home(self):
        self.client.force_login(self.volunteer)

        response = self.client.get(reverse("home"))

        self.assertContains(response, "is pending verification")

    def test_notice_goes_away_once_verified(self):
        self.organization.verification_status = "verified"
        self.organization.save()
        self.client.force_login(self.volunteer)

        response = self.client.get(reverse("home"))

        self.assertNotContains(response, "pending verification")
        self.assertNotContains(response, "was not verified")

    def test_admin_can_open_an_organization_with_its_members(self):
        admin_user = User.objects.create_superuser(username="site_admin", password="TestPass123!")
        self.client.force_login(admin_user)

        response = self.client.get(
            reverse("admin:accounts_organization_change", args=[self.organization.pk])
        )

        self.assertContains(response, "vol@example.com")


class ProfileTests(TestCase):

    def setUp(self):
        self.url = reverse("accounts:profile")
        self.user = User.objects.create_user(
            username="ali.raza@example.com",
            email="ali.raza@example.com",
            first_name="Ali",
            last_name="Raza",
            phone="03001234567",
            work_area="Saddar",
            password="TestPass123!",
        )
        self.client.force_login(self.user)
        self.valid_data = {"full_name": "Ali Raza", "phone": "0300 1234567", "work_area": "Saddar"}

    def test_you_must_be_logged_in(self):
        self.client.logout()

        response = self.client.get(self.url)

        self.assertRedirects(response, f"{reverse('accounts:login')}?next={self.url}")

    def test_page_shows_current_details_and_read_only_email(self):
        response = self.client.get(self.url)

        self.assertContains(response, 'value="Ali Raza"')
        self.assertContains(response, 'value="03001234567"')
        self.assertContains(response, 'value="Saddar"')
        self.assertContains(response, 'value="ali.raza@example.com"')
        self.assertContains(response, "readonly")

    def test_changes_are_saved_and_shown_immediately(self):
        data = {"full_name": "Ali Hassan Raza", "phone": "+92 321 7654321", "work_area": "Korangi"}

        response = self.client.post(self.url, data, follow=True)

        self.assertRedirects(response, self.url)
        self.assertContains(response, "Profile saved.")
        self.assertContains(response, 'Ali Hassan Raza <span class="text-body-secondary">(Worker)</span>')  # top bar
        self.assertContains(response, "<h1>Ali Hassan Raza</h1>")
        self.user.refresh_from_db()
        self.assertEqual(self.user.get_full_name(), "Ali Hassan Raza")
        self.assertEqual(self.user.phone, "03217654321")
        self.assertEqual(self.user.work_area, "Korangi")

    def test_email_and_role_cannot_be_changed_here(self):
        data = {**self.valid_data, "email": "new@example.com", "role": "admin"}

        self.client.post(self.url, data)

        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "ali.raza@example.com")
        self.assertEqual(self.user.role, "worker")

    def test_name_is_required(self):
        response = self.client.post(self.url, {**self.valid_data, "full_name": ""})

        self.assertEqual(set(response.context["form"].errors), {"full_name"})

    def test_phone_must_be_a_pakistani_mobile(self):
        response = self.client.post(self.url, {**self.valid_data, "phone": "12345"})

        self.assertContains(response, "Enter a Pakistani mobile number")

    def test_phone_of_another_account_is_rejected(self):
        User.objects.create_user(username="other", phone="03111234567", password="TestPass123!")

        response = self.client.post(self.url, {**self.valid_data, "phone": "0311 1234567"})

        self.assertContains(response, "Another account already uses this phone number.")

    def test_user_with_email_can_remove_their_phone(self):
        self.client.post(self.url, {**self.valid_data, "phone": ""})

        self.user.refresh_from_db()
        self.assertEqual(self.user.phone, "")

    def test_phone_only_user_must_keep_a_phone(self):
        phone_user = User.objects.create_user(
            username="03119876543", phone="03119876543", password="TestPass123!"
        )
        self.client.force_login(phone_user)

        response = self.client.post(self.url, {"full_name": "Sara Khan", "phone": ""})

        self.assertEqual(set(response.context["form"].errors), {"phone"})

    def test_phone_only_user_logs_in_with_their_new_number(self):
        phone_user = User.objects.create_user(
            username="03119876543", phone="03119876543", password="TestPass123!"
        )
        self.client.force_login(phone_user)

        self.client.post(self.url, {"full_name": "Sara Khan", "phone": "0333 5550000"})
        self.client.logout()

        phone_user.refresh_from_db()
        self.assertEqual(phone_user.username, "03335550000")
        response = self.client.post(
            reverse("accounts:login"), {"username": "0333 5550000", "password": "TestPass123!"}
        )
        self.assertRedirects(response, reverse("home"))

    def test_profile_is_linked_from_sidebar_and_top_bar(self):
        response = self.client.get(reverse("home"))

        self.assertContains(response, f'href="{self.url}"', count=2)

    def test_profile_link_is_marked_current_on_its_page(self):
        response = self.client.get(self.url)

        self.assertContains(response, f'class="nav-link active" href="{self.url}" aria-current="page"')


class ChangePasswordTests(TestCase):

    def setUp(self):
        self.url = reverse("accounts:password_change")
        self.user = User.objects.create_user(
            username="ali@example.com", email="ali@example.com", password="OldPass-2026!"
        )
        self.client.force_login(self.user)
        self.new = {"new_password1": "NewPass-2026!", "new_password2": "NewPass-2026!"}

    def test_you_must_be_logged_in(self):
        self.client.logout()

        response = self.client.get(self.url)

        self.assertRedirects(response, f"{reverse('accounts:login')}?next={self.url}")

    def test_profile_links_here(self):
        self.assertContains(self.client.get(reverse("accounts:profile")), f'href="{self.url}"')

    def test_current_password_is_required(self):
        response = self.client.post(self.url, {"old_password": "wrong", **self.new})

        self.assertContains(response, "Your old password was entered incorrectly.")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("OldPass-2026!"))

    def test_password_is_changed_and_you_stay_logged_in(self):
        response = self.client.post(self.url, {"old_password": "OldPass-2026!", **self.new}, follow=True)

        self.assertRedirects(response, reverse("accounts:profile"))
        self.assertContains(response, "Password changed.")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewPass-2026!"))
        self.assertIn("_auth_user_id", self.client.session)

    def test_changing_password_cancels_old_reset_links(self):
        token = default_token_generator.make_token(self.user)

        self.client.post(self.url, {"old_password": "OldPass-2026!", **self.new})

        self.user.refresh_from_db()
        self.assertFalse(default_token_generator.check_token(self.user, token))


class ForgotPasswordTests(TestCase):

    def setUp(self):
        self.url = reverse("accounts:password_reset")
        self.user = User.objects.create_user(
            username="ali@example.com", email="ali@example.com", first_name="Ali", password="OldPass-2026!"
        )
        self.new = {"new_password1": "NewPass-2026!", "new_password2": "NewPass-2026!"}

    def ask_for_link(self):
        self.client.post(self.url, {"email": "Ali@Example.com"})
        self.assertEqual(len(mail.outbox), 1)
        return re.search(r"https?://\S+", mail.outbox[0].body).group(0)

    def use_link(self, link):
        page = self.client.get(link, follow=True)  # Django moves the token out of the URL first
        set_password_url = page.redirect_chain[-1][0]
        return self.client.post(set_password_url, self.new, follow=True)

    def test_login_page_links_here(self):
        self.assertContains(self.client.get(reverse("accounts:login")), f'href="{self.url}"')

    def test_reset_email_is_sent_with_a_link(self):
        link = self.ask_for_link()

        self.assertEqual(mail.outbox[0].subject, "Reset your SafeCity password")
        self.assertEqual(mail.outbox[0].to, ["ali@example.com"])
        self.assertIn("/accounts/password/reset/", link)

    def test_unknown_email_gets_the_same_page_and_no_email(self):
        response = self.client.post(self.url, {"email": "nobody@example.com"})

        self.assertRedirects(response, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 0)

    def test_link_sets_a_new_password(self):
        response = self.use_link(self.ask_for_link())

        self.assertRedirects(response, reverse("accounts:login"))
        self.assertContains(response, "Password reset. Log in with your new password.")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewPass-2026!"))

    def test_link_works_only_once(self):
        link = self.ask_for_link()
        self.use_link(link)

        response = self.client.get(link, follow=True)

        self.assertContains(response, "This link doesn't work")

    def test_link_expires_after_30_minutes(self):
        self.assertEqual(settings.PASSWORD_RESET_TIMEOUT, 30 * 60)
        link = self.ask_for_link()

        in_31_minutes = datetime.now() + timedelta(minutes=31)
        with mock.patch.object(PasswordResetTokenGenerator, "_now", return_value=in_31_minutes):
            response = self.client.get(link, follow=True)

        self.assertContains(response, "This link doesn't work")
