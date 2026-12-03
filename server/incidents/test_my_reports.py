"""Reporters can get back to a report's status after leaving its page.

Workers: My reports, and a card on Home while a report is open.
Bystanders without an account: the browser they reported from links back from Home.
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse

from cooling_points.models import CoolingCenter

from .models import IncidentReport
from .my_reports import REMEMBERED, SESSION_KEY
from .tests import REPORT_URL, FreshCacheTestCase

User = get_user_model()
MY_REPORTS_URL = reverse("incidents:my_reports")
HOME_URL = reverse("home")
PIN = {"latitude": "24.852921", "longitude": "67.020605"}


def status_url(report):
    return reverse("incidents:report_received", args=[report.public_id])


def make_report(reporter=None, **fields):
    data = {"latitude": Decimal(PIN["latitude"]), "longitude": Decimal(PIN["longitude"]), "victim_status": "conscious"}
    data.update(fields)
    return IncidentReport.objects.create(reporter=reporter, **data)


class MyReportsTestBase(FreshCacheTestCase):

    @classmethod
    def setUpTestData(cls):
        cls.worker = User.objects.create_user(username="mine_worker", password="TestPass123!", role="worker")
        cls.other_worker = User.objects.create_user(username="mine_other", password="TestPass123!", role="worker")
        cls.volunteer = User.objects.create_user(username="mine_volunteer", password="TestPass123!", role="volunteer")
        cls.center = CoolingCenter.objects.create(
            name="Regal Chowk Cooling Tent", manager=cls.volunteer, address="Saddar, Karachi", capacity=30,
            latitude="24.860500", longitude="67.024400", approval_status="approved", status="open",
        )


class MyReportsPageTests(MyReportsTestBase):

    def test_signing_in_is_required(self):
        response = self.client.get(MY_REPORTS_URL)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={MY_REPORTS_URL}", fetch_redirect_response=False)

    def test_lists_only_the_users_own_reports_newest_first_with_status_links(self):
        older = make_report(self.worker, note="first")
        newer = make_report(self.worker, note="second")
        someone_elses = make_report(self.other_worker)
        bystanders = make_report(None)
        self.client.force_login(self.worker)
        response = self.client.get(MY_REPORTS_URL)
        content = response.content.decode()
        self.assertContains(response, f'href="{status_url(newer)}"')
        self.assertContains(response, f'href="{status_url(older)}"')
        self.assertLess(content.index(f"Report #{newer.pk}:"), content.index(f"Report #{older.pk}:"))
        self.assertNotContains(response, status_url(someone_elses))
        self.assertNotContains(response, status_url(bystanders))

    def test_each_report_says_where_it_stands(self):
        make_report(self.worker)
        make_report(self.worker, status="accepted", accepted_center=self.center, response_type="dispatch")
        make_report(self.worker, status="resolved", accepted_center=self.center, outcome="hospital")
        self.client.force_login(self.worker)
        response = self.client.get(MY_REPORTS_URL)
        self.assertContains(response, "Waiting for a center to accept.")
        self.assertContains(response, "Help is coming: Regal Chowk Cooling Tent accepted it.")
        self.assertContains(response, "Resolved: Taken to hospital.")

    def test_archived_reports_are_left_out(self):
        archived = make_report(self.worker, status="archived")
        self.client.force_login(self.worker)
        response = self.client.get(MY_REPORTS_URL)
        self.assertNotContains(response, status_url(archived))
        self.assertContains(response, "No reports yet")

    def test_a_report_sent_while_signed_in_shows_up(self):
        self.client.force_login(self.worker)
        self.client.post(REPORT_URL, {**PIN, "victim_status": "unconscious", "note": ""})
        report = IncidentReport.objects.get(reporter=self.worker)
        self.assertContains(self.client.get(MY_REPORTS_URL), f'href="{status_url(report)}"')

    def test_workers_get_a_my_reports_link(self):
        self.client.force_login(self.worker)
        response = self.client.get(HOME_URL)
        self.assertContains(response, f'href="{MY_REPORTS_URL}"')


class WorkerHomeTests(MyReportsTestBase):

    def test_home_shows_an_open_report_with_a_link_to_its_status(self):
        report = make_report(self.worker, status="accepted", accepted_center=self.center, response_type="on_site")
        self.client.force_login(self.worker)
        response = self.client.get(HOME_URL)
        self.assertContains(response, "Your open report")
        self.assertContains(response, f'href="{status_url(report)}"')
        self.assertContains(response, "Help is coming: Regal Chowk Cooling Tent accepted it.")

    def test_finished_reports_stay_off_home(self):
        resolved = make_report(self.worker, status="resolved", accepted_center=self.center, outcome="recovered")
        self.client.force_login(self.worker)
        response = self.client.get(HOME_URL)
        self.assertNotContains(response, "Your open report")
        self.assertNotContains(response, status_url(resolved))

    def test_another_workers_open_report_is_not_shown(self):
        someone_elses = make_report(self.other_worker)
        self.client.force_login(self.worker)
        self.assertNotContains(self.client.get(HOME_URL), status_url(someone_elses))


class BystanderReportsTests(MyReportsTestBase):

    def send_report(self):
        self.client.post(REPORT_URL, {**PIN, "victim_status": "conscious", "note": ""})
        return IncidentReport.objects.latest("created_at")

    def test_home_links_back_to_a_report_sent_from_this_browser(self):
        report = self.send_report()
        response = self.client.get(HOME_URL)
        self.assertContains(response, "Reports you sent from this browser")
        self.assertContains(response, f'href="{status_url(report)}"')

    def test_another_browser_does_not_see_it(self):
        report = self.send_report()
        self.client.logout()  # a fresh session, like another phone
        response = self.client.get(HOME_URL)
        self.assertNotContains(response, "Reports you sent from this browser")
        self.assertNotContains(response, status_url(report))

    def test_only_the_latest_few_are_remembered(self):
        reports = [self.send_report() for _ in range(REMEMBERED + 1)]
        self.assertEqual(self.client.session[SESSION_KEY], [str(r.public_id) for r in reversed(reports[1:])])
        self.assertNotContains(self.client.get(HOME_URL), status_url(reports[0]))

    def test_archived_reports_are_left_out(self):
        report = self.send_report()
        IncidentReport.objects.filter(pk=report.pk).update(status="archived")
        self.assertNotContains(self.client.get(HOME_URL), status_url(report))

    def test_signed_in_reports_are_not_kept_in_the_browser(self):
        self.client.force_login(self.worker)
        self.send_report()
        self.assertNotIn(SESSION_KEY, self.client.session)
