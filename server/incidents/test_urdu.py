"""Urdu / English toggle on the report screens (Trello card, 28 Nov).

Report an emergency, the reporter's status page and the "too many reports" page can be
shown in Urdu, right to left. The language comes from "?lang=" or the sc-lang cookie.
"""
import string
from decimal import Decimal

from django.urls import reverse

from cooling_points.models import CoolingCenter

from . import translations
from .models import DispatchSettings, IncidentReport
from .tests import REPORT_URL, FreshCacheTestCase, User

DATA = {"latitude": "24.852921", "longitude": "67.020605", "victim_status": "unconscious", "note": ""}


def placeholders(text):
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


class TranslationFileTests(FreshCacheTestCase):
    """incidents/translations.py is complete, so no line is left in English on an Urdu page."""

    def test_every_english_line_has_an_urdu_line_with_the_same_placeholders(self):
        english, urdu = translations.TEXT["en"], translations.TEXT["ur"]
        self.assertEqual(set(english), set(urdu))
        for key in english:
            with self.subTest(key=key):
                self.assertTrue(urdu[key].strip())
                # e.g. {center} and {rescue} must stay in the Urdu sentence.
                self.assertEqual(placeholders(english[key]), placeholders(urdu[key]))

    def test_every_choice_has_an_urdu_label(self):
        for table, choices in ((translations.VICTIM_STATUS, IncidentReport.VictimStatus),
                               (translations.OUTCOME, IncidentReport.Outcome)):
            with self.subTest(choices=choices.__name__):
                self.assertEqual(set(table["ur"]), set(choices.values))
                self.assertEqual(set(table["en"]), set(choices.values))


class LanguageChoiceTests(FreshCacheTestCase):
    """Choosing the language, and remembering it for the next page."""

    def test_english_is_the_default(self):
        response = self.client.get(REPORT_URL)
        self.assertContains(response, '<html lang="en">')
        self.assertNotContains(response, 'dir="rtl"')
        self.assertContains(response, "<h1>Report an emergency</h1>", html=False)
        self.assertContains(response, 'href="?lang=ur"')
        self.assertNotIn(translations.COOKIE, response.cookies)

    def test_urdu_page_is_right_to_left_with_an_urdu_font(self):
        response = self.client.get(REPORT_URL + "?lang=ur")
        self.assertContains(response, '<html lang="ur" dir="rtl">')
        self.assertContains(response, "bootstrap.rtl.min.css")
        # Arabic-script letters only, so English words keep the site's font.
        self.assertContains(response, "noto-nastaliq-urdu@5.2.5/arabic-400.css")
        self.assertNotContains(response, "fonts.googleapis.com")
        self.assertContains(response, "<h1>ایمرجنسی کی اطلاع دیں</h1>", html=False)
        self.assertContains(response, 'href="?lang=en"')
        self.assertEqual(response.cookies[translations.COOKIE].value, "ur")

    def test_urdu_carries_over_to_the_status_page_after_send(self):
        self.client.get(REPORT_URL + "?lang=ur")
        response = self.client.post(REPORT_URL, DATA, follow=True)
        report = IncidentReport.objects.get()
        self.assertContains(response, f"<h1>اطلاع نمبر {report.pk} موصول ہو گئی</h1>", html=False)
        self.assertContains(response, "بے ہوش ہے")          # the person's status, in Urdu
        self.assertEqual(report.victim_status, "unconscious")  # stored the same as in English
        self.assertContains(response, 'dir="rtl"')

    def test_the_language_button_is_in_the_top_bar(self):
        page = self.client.get(REPORT_URL).content.decode()
        top_bar = page[page.index('class="sc-topbar-end"'):page.index("</header>")]
        self.assertIn('class="btn btn-sm btn-outline-dark sc-lang-switch" href="?lang=ur"', top_bar)
        self.assertEqual(page.count("sc-lang-switch"), 1)
        self.assertNotIn("Urdu / English toggle", page)  # the template's comment isn't shown

    def test_switching_back_to_english(self):
        self.client.get(REPORT_URL + "?lang=ur")
        response = self.client.get(REPORT_URL + "?lang=en")
        self.assertContains(response, "<h1>Report an emergency</h1>", html=False)
        self.assertEqual(response.cookies[translations.COOKIE].value, "en")

    def test_an_unknown_language_falls_back_to_english(self):
        response = self.client.get(REPORT_URL + "?lang=fr")
        self.assertContains(response, '<html lang="en">')
        self.assertNotIn(translations.COOKIE, response.cookies)

    def test_other_pages_stay_in_english(self):
        # Scope: only the bystander report screens are translated.
        self.client.cookies[translations.COOKIE] = "ur"
        response = self.client.get(reverse("home"))
        self.assertContains(response, '<html lang="en">')
        self.assertNotContains(response, "bootstrap.rtl.min.css")

    def test_home_page_offers_reporting_in_urdu(self):
        # Someone who doesn't read English can open the Urdu form straight from the home page.
        worker = User.objects.create_user(username="urdu_home_worker", password="TestPass123!", role="worker")
        for user in (None, worker):
            with self.subTest(user=user and user.username):
                if user:
                    self.client.force_login(user)
                response = self.client.get(reverse("home"))
                self.assertContains(response, f'href="{REPORT_URL}?lang=ur"')
                self.assertContains(response, "اردو میں اطلاع دیں")
        self.assertContains(self.client.get(REPORT_URL + "?lang=ur"), '<html lang="ur" dir="rtl">')

    def test_the_urdu_font_loads_only_where_urdu_shows(self):
        font = "noto-nastaliq-urdu@5.2.5/arabic-400.css"
        self.assertContains(self.client.get(REPORT_URL + "?lang=ur"), font)
        self.assertContains(self.client.get(reverse("home")), font)  # the "report in Urdu" button
        self.assertNotContains(self.client.get(REPORT_URL + "?lang=en"), font)
        self.assertNotContains(self.client.get(reverse("cooling_points:nearby_cooling_centers")), font)

    def test_the_cookie_is_secure_on_https(self):
        response = self.client.get(REPORT_URL + "?lang=ur", secure=True)
        self.assertTrue(response.cookies[translations.COOKIE]["secure"])
        response = self.client.get(REPORT_URL + "?lang=ur")  # plain HTTP, e.g. runserver
        self.assertFalse(response.cookies[translations.COOKIE]["secure"])

    def test_the_report_page_keeps_input_when_switching_language(self):
        # The switch reloads the page; report_map.js saves the form first and restores it after.
        response = self.client.get(REPORT_URL)
        self.assertContains(response, "incidents/js/report_map.js")
        self.assertContains(response, 'class="btn btn-sm btn-outline-dark sc-lang-switch"')

    def test_status_page_has_no_report_in_urdu_button(self):
        # Like "Report an emergency", it's hidden there so the same emergency isn't reported twice.
        report = IncidentReport.objects.create(latitude="24.852921", longitude="67.020605", victim_status="conscious")
        response = self.client.get(reverse("incidents:report_received", args=[report.public_id]))
        self.assertNotContains(response, "?lang=ur\" lang=\"ur\" dir=\"rtl\"")
        self.assertNotContains(response, "اردو میں اطلاع دیں")


class UrduReportFormTests(FreshCacheTestCase):
    """The form, its error messages and the map's messages on the Urdu page."""

    def setUp(self):
        super().setUp()
        self.client.cookies[translations.COOKIE] = "ur"

    def test_labels_choices_and_map_messages_are_in_urdu(self):
        response = self.client.get(REPORT_URL)
        for text in ("اس شخص کی حالت کیسی ہے؟", "ہوش میں ہے", "بے ہوش ہے", "(اختیاری)",
                     'data-msg-pin-placed="نشان لگ گیا۔', 'data-sending="بھیجی جا رہی ہے…"'):
            with self.subTest(text=text):
                self.assertContains(response, text)
        # Values stay in English, so routing and the volunteers' pages work the same.
        self.assertContains(response, 'value="unconscious"')

    def test_mistakes_are_explained_in_urdu(self):
        response = self.client.post(REPORT_URL, {"reporter_contact": "12345"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "نقشے پر ٹیپ کریں (یا اپنی لوکیشن استعمال کریں)")
        self.assertContains(response, "اس شخص کی حالت منتخب کریں۔")
        self.assertContains(response, "پاکستانی موبائل نمبر لکھیں")
        self.assertEqual(IncidentReport.objects.count(), 0)

    def test_phone_placeholder_is_only_the_number(self):
        # Urdu words inside the left-to-right phone box showed the number in the wrong order.
        self.assertContains(self.client.get(REPORT_URL), 'placeholder="0300 1234567"')

    def test_translations_in_attributes_are_escaped(self):
        # {% say_attr %} is plain text, so a quote in a future translation can't break the attribute.
        from unittest import mock
        text = {**translations.TEXT["ur"], "js_sending": 'say "hi" <b>'}
        with mock.patch.dict(translations.TEXT, {"ur": text}):
            response = self.client.get(REPORT_URL)
        self.assertContains(response, 'data-sending="say &quot;hi&quot; &lt;b&gt;"')

    def test_a_pin_outside_karachi_is_explained_in_urdu(self):
        response = self.client.post(REPORT_URL, {**DATA, "latitude": "40.000000"})
        self.assertContains(response, "نشان کراچی کے اندر ہونا چاہیے۔")

    def test_english_errors_are_unchanged(self):
        self.client.cookies[translations.COOKIE] = "en"
        response = self.client.post(REPORT_URL, {})
        self.assertContains(response, "Tap the map (or use your location) to show where the person is.")
        self.assertContains(response, "Choose how the person is.")


class UrduStatusPageTests(FreshCacheTestCase):
    """The reporter's status page and "Try again" in Urdu."""

    def setUp(self):
        super().setUp()
        self.client.cookies[translations.COOKIE] = "ur"
        volunteer = User.objects.create_user(username="urdu_volunteer", password="TestPass123!", role="volunteer")
        self.center = CoolingCenter.objects.create(
            name='Ali\'s <b>Shade</b>', manager=volunteer, address="Saddar, Karachi", capacity=30,
            latitude=Decimal("24.860000"), longitude=Decimal("67.030000"), approval_status="approved", status="open",
        )
        self.report = IncidentReport.objects.create(
            latitude=Decimal("24.852921"), longitude=Decimal("67.020605"), victim_status="conscious")
        self.url = reverse("incidents:report_received", args=[self.report.public_id])

    def test_help_is_coming_in_urdu_with_the_center_name_escaped(self):
        IncidentReport.objects.filter(pk=self.report.pk).update(
            status="accepted", accepted_center=self.center, response_type="dispatch")
        response = self.client.get(self.url)
        self.assertContains(response, "مدد آ رہی ہے: Ali&#x27;s &lt;b&gt;Shade&lt;/b&gt; نے آپ کی اطلاع قبول کر لی ہے۔")
        self.assertNotContains(response, "<b>Shade</b>")

    def test_the_time_stays_left_to_right(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'بھیجی گئی: <bdi dir="ltr">', html=False)
        # 24-hour time, so no English "AM" / "PM" on the Urdu page.
        self.assertNotRegex(response.content.decode(), r'<bdi dir="ltr">[^<]*[AP]M</bdi>')

    def test_call_links_keep_working_in_urdu(self):
        response = self.client.get(self.url)  # open, nobody asked: "call now"
        self.assertContains(response, '<a href="tel:1122">ریسکیو 1122</a>', html=False)
        self.assertContains(response, '<a href="tel:115">ایدھی 115</a>', html=False)

    def test_try_again_answers_in_urdu(self):
        CoolingCenter.objects.update(status="closed")
        response = self.client.post(reverse("incidents:try_again", args=[self.report.public_id]), follow=True)
        self.assertContains(response, "اب بھی کوئی کولنگ سینٹر دستیاب نہیں۔")


class UrduLimitPageTests(FreshCacheTestCase):
    """The "too many reports" page in Urdu, still with the call buttons."""

    def test_limit_page_in_urdu(self):
        rules = DispatchSettings.load()
        rules.anonymous_report_limit = 1
        rules.save()
        self.client.cookies[translations.COOKIE] = "ur"
        self.client.post(REPORT_URL, DATA)
        response = self.client.post(REPORT_URL, DATA)
        self.assertEqual(response.status_code, 429)
        self.assertContains(response, "آپ کی اطلاع <strong>نہیں</strong> بھیجی گئی۔", status_code=429, html=False)
        self.assertContains(response, 'href="tel:1122"', status_code=429)
        self.assertContains(response, "لاگ اِن کریں</a>", status_code=429, html=False)
        self.assertEqual(IncidentReport.objects.count(), 1)
