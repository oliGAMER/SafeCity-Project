"""US-4.8: an admin archives a resolved or mistaken report; it leaves the lists but stays on record."""
from django.contrib.auth import get_user_model
from django.urls import reverse

from core.test_utils import confirm_button

from .models import DispatchPing, IncidentReport
from .test_accept import REQUESTS_DATA_URL, DispatchTestBase

User = get_user_model()
LIST_URL = reverse("incidents:incident_list")


class ArchiveTestBase(DispatchTestBase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.admin_user = User.objects.create_user(username="archive_admin", password="TestPass123!", role="admin")

    def archive(self, report=None, user=None):
        self.client.force_login(user or self.admin_user)
        url = reverse("incidents:archive_incident", args=[(report or self.report).pk])
        return self.client.post(url, follow=True)

    def resolve_report(self):
        self.accept("Edhi Point")
        self.answer("resolve", "Edhi Point", outcome="recovered")
        self.report.refresh_from_db()

    def incident_list(self, query=""):
        self.client.force_login(self.admin_user)
        return self.client.get(LIST_URL + query)


class ArchiveWithAPromptTests(ArchiveTestBase):
    """Card item 1: an admin can archive a resolved or mistaken report after a confirmation prompt."""

    def test_the_incident_list_offers_archive_with_a_prompt(self):
        response = self.incident_list()
        self.assertContains(response, f"#{self.report.pk}")
        self.assertContains(response, f'action="{reverse("incidents:archive_incident", args=[self.report.pk])}"')
        button = confirm_button(response, f"Archive report #{self.report.pk}?")
        self.assertIn("data-confirm-danger", button)
        # Still open: the prompt warns to only archive it if it was a mistake.
        self.assertIn("It is still open, so only archive it if it was a mistake.", button["data-confirm-body"])

    def test_a_resolved_report_can_be_archived(self):
        self.resolve_report()
        response = self.archive()
        self.assertContains(response, f"Report #{self.report.pk} archived.")
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, IncidentReport.Status.ARCHIVED)
        self.assertEqual(self.report.outcome, IncidentReport.Outcome.RECOVERED)  # the record is unchanged otherwise

    def test_a_mistaken_open_report_can_be_archived_and_no_center_can_take_it(self):
        self.archive()
        response = self.accept("Gulshan")
        self.assertContains(response, f"Report #{self.report.pk} is no longer waiting for an answer.")
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, IncidentReport.Status.ARCHIVED)
        self.assertIsNone(self.report.accepted_center)

    def test_an_accepted_report_archived_by_mistake_cannot_be_resolved(self):
        self.accept("Edhi Point")
        self.archive()
        response = self.answer("resolve", "Edhi Point", outcome="recovered")
        self.assertContains(response, f"Only the center that accepted report #{self.report.pk} can resolve it.")
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, IncidentReport.Status.ARCHIVED)

    def test_archiving_twice_changes_nothing(self):
        self.archive()
        response = self.archive()
        self.assertContains(response, f"Report #{self.report.pk} is already archived.")

    def test_the_admin_home_and_sidebar_link_to_incidents(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("home"))
        self.assertContains(response, f'href="{LIST_URL}"', count=2)


class ArchivedIsHiddenButKeptTests(ArchiveTestBase):
    """Card item 2: an archived report is hidden from active and default lists and kept (status archived)."""

    def test_it_is_hidden_from_the_default_incident_list_and_shown_under_archived(self):
        kept = IncidentReport.objects.create(latitude="24.86", longitude="67.03", victim_status="conscious")
        self.archive()
        default = self.incident_list()
        self.assertNotContains(default, f"<th scope=\"row\">#{self.report.pk}</th>", html=True)
        self.assertContains(default, f"<th scope=\"row\">#{kept.pk}</th>", html=True)
        archived = self.incident_list("?show=archived")
        self.assertContains(archived, f"<th scope=\"row\">#{self.report.pk}</th>", html=True)
        self.assertNotContains(archived, f"<th scope=\"row\">#{kept.pk}</th>", html=True)
        self.assertNotContains(archived, reverse("incidents:archive_incident", args=[self.report.pk]))

    def test_it_leaves_the_volunteers_requests_and_the_new_request_alert(self):
        self.archive()
        for name in self.centers:
            with self.subTest(center=name):
                response = self.requests_page(name)
                self.assertNotContains(response, f"Report #{self.report.pk}")
                self.assertEqual(self.client.get(REQUESTS_DATA_URL).json(), {"pings": [], "waiting": 0})

    def test_it_is_kept_in_the_database_with_its_pings(self):
        self.archive()
        self.assertTrue(IncidentReport.objects.filter(pk=self.report.pk, status="archived").exists())
        self.assertEqual(DispatchPing.objects.filter(incident=self.report).count(), 3)
        superuser = User.objects.create_superuser(username="archive_super", password="TestPass123!")
        self.client.force_login(superuser)
        delete_url = reverse("admin:incidents_incidentreport_delete", args=[self.report.pk])
        self.assertEqual(self.client.get(delete_url).status_code, 403)

    def test_the_reporter_page_says_it_is_closed_and_stops_checking(self):
        self.archive()
        response = self.status_page()
        self.assertContains(response, "This report is closed.")
        self.assertContains(response, "data-final")
        self.assertNotContains(response, "Try again")
        self.assertNotContains(response, "this page updates every 10 seconds")
        self.client.logout()
        response = self.client.post(reverse("incidents:try_again", args=[self.report.public_id]), follow=True)
        self.assertContains(response, "This report is closed.")
        self.assertEqual(self.report.pings.count(), 3)


class OnlyAdminsTests(ArchiveTestBase):
    """Card item 3: only admins can archive a report (403 for other roles)."""

    def test_other_roles_get_403_and_nothing_changes(self):
        for user in (self.worker, self.volunteers["Edhi Point"]):
            with self.subTest(role=user.role):
                self.client.force_login(user)
                url = reverse("incidents:archive_incident", args=[self.report.pk])
                self.assertEqual(self.client.post(url).status_code, 403)
                self.assertEqual(self.client.get(LIST_URL).status_code, 403)
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, IncidentReport.Status.OPEN)

    def test_guests_must_log_in(self):
        url = reverse("incidents:archive_incident", args=[self.report.pk])
        self.assertRedirects(self.client.post(url), f'{reverse("accounts:login")}?next={url}', fetch_redirect_response=False)
        self.assertRedirects(self.client.get(LIST_URL), f'{reverse("accounts:login")}?next={LIST_URL}')

    def test_archive_must_be_posted(self):
        self.client.force_login(self.admin_user)
        url = reverse("incidents:archive_incident", args=[self.report.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(reverse("incidents:archive_incident", args=[999999])).status_code, 404)

    def test_other_roles_do_not_see_the_incidents_link(self):
        for user in (self.worker, self.volunteers["Edhi Point"]):
            with self.subTest(role=user.role):
                self.client.force_login(user)
                self.assertNotContains(self.client.get(reverse("home")), f'href="{LIST_URL}"')
