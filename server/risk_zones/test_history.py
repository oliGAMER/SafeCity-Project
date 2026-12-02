import csv
import io
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .history import HistoryFilterForm, history_queryset, zone_summaries
from .models import RiskZone, SeverityChange


def local(year, month, day, hour=12, minute=0):
    return timezone.make_aware(datetime(year, month, day, hour, minute))


def make_zone(name="Lyari", lat="24.860000", **extra):
    return RiskZone.objects.create(
        name=name, center_latitude=Decimal(lat), center_longitude=Decimal("67.000000"),
        radius_meters=1000, **extra,
    )


def make_change(zone, old, new, when, heat_index="45.00"):
    return SeverityChange.objects.create(
        zone=zone, old_severity=old, new_severity=new, changed_at=when,
        heat_index=None if heat_index is None else Decimal(heat_index),
    )


class HistoryTestBase(TestCase):

    def setUp(self):
        User = get_user_model()
        self.admin_user = User.objects.create_user(username="hist_admin2", password="TestPass123!", role="admin")
        self.worker = User.objects.create_user(username="hist_worker", password="TestPass123!", role="worker")
        self.volunteer = User.objects.create_user(username="hist_vol", password="TestPass123!", role="volunteer")
        self.lyari = make_zone("Lyari")
        self.korangi = make_zone("Korangi", "24.900000")
        self.c1 = make_change(self.lyari, "none", "watch", local(2026, 11, 1, 9), "33.00")
        self.c2 = make_change(self.lyari, "watch", "warning", local(2026, 11, 3, 14), "42.50")
        self.c3 = make_change(self.lyari, "warning", "none", local(2026, 11, 5, 20), "30.00")
        self.c4 = make_change(self.korangi, "none", "emergency", local(2026, 11, 3, 15), "53.00")
        self.page = reverse("risk_zones:severity_history")
        self.export = reverse("risk_zones:severity_history_export")

    def shown(self, response):
        return [c.pk for c in response.context["page_obj"]]


class HistoryAccessTests(HistoryTestBase):

    def test_anonymous_is_sent_to_log_in(self):
        for url in (self.page, self.export):
            self.assertEqual(self.client.get(url).status_code, 302)

    def test_only_admins_may_view_or_export(self):
        for user in (self.worker, self.volunteer):
            self.client.force_login(user)
            for url in (self.page, self.export):
                with self.subTest(role=user.role, url=url):
                    self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.get(self.page).status_code, 200)

    def test_pages_only_allow_get(self):
        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.post(self.page).status_code, 405)
        self.assertEqual(self.client.post(self.export).status_code, 405)


class HistoryFilterTests(HistoryTestBase):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin_user)

    def test_no_filters_shows_everything_newest_first(self):
        response = self.client.get(self.page)
        self.assertEqual(self.shown(response), [self.c3.pk, self.c4.pk, self.c2.pk, self.c1.pk])

    def test_filter_by_zone(self):
        response = self.client.get(self.page, {"zone": self.lyari.pk})
        self.assertEqual(self.shown(response), [self.c3.pk, self.c2.pk, self.c1.pk])

    def test_date_range_includes_both_end_days(self):
        response = self.client.get(self.page, {"start": "2026-11-03", "end": "2026-11-05"})
        self.assertEqual(self.shown(response), [self.c3.pk, self.c4.pk, self.c2.pk])

    def test_single_day_range(self):
        response = self.client.get(self.page, {"start": "2026-11-03", "end": "2026-11-03"})
        self.assertEqual(self.shown(response), [self.c4.pk, self.c2.pk])

    def test_only_a_start_or_only_an_end(self):
        self.assertEqual(
            self.shown(self.client.get(self.page, {"start": "2026-11-04"})), [self.c3.pk])
        self.assertEqual(
            self.shown(self.client.get(self.page, {"end": "2026-11-01"})), [self.c1.pk])

    def test_zone_and_dates_combine(self):
        response = self.client.get(
            self.page, {"zone": self.lyari.pk, "start": "2026-11-02", "end": "2026-11-04"})
        self.assertEqual(self.shown(response), [self.c2.pk])

    def test_end_of_day_boundaries_use_local_time(self):
        late = make_change(self.korangi, "emergency", "none", local(2026, 11, 7, 23, 59))
        early = make_change(self.korangi, "none", "watch", local(2026, 11, 8, 0, 0))
        response = self.client.get(self.page, {"start": "2026-11-07", "end": "2026-11-07"})
        self.assertEqual(self.shown(response), [late.pk])
        self.assertNotIn(early.pk, self.shown(response))

    def test_bad_input_shows_errors_and_no_rows(self):
        for params, message in (
            ({"start": "not-a-date"}, "Enter a valid date."),
            ({"start": "2026-11-05", "end": "2026-11-01"}, "start date must be on or before"),
            ({"zone": "9999"}, "Select a valid choice"),
        ):
            with self.subTest(params=params):
                response = self.client.get(self.page, params)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, message)
                self.assertEqual(self.shown(response), [])
                self.assertEqual(response.context["summaries"], [])

    def test_empty_range_shows_the_empty_state(self):
        response = self.client.get(self.page, {"start": "2030-01-01"})
        self.assertContains(response, "No severity changes found")

    def test_archived_zones_keep_their_history_and_stay_selectable(self):
        RiskZone.objects.filter(pk=self.korangi.pk).update(is_archived=True)
        response = self.client.get(self.page)
        self.assertIn(self.c4.pk, self.shown(response))
        self.assertContains(response, "Korangi (archived)")

    def test_filters_stay_filled_in_after_applying(self):
        response = self.client.get(self.page, {"zone": self.lyari.pk, "start": "2026-11-02"})
        self.assertContains(response, 'value="2026-11-02"')
        self.assertContains(response, f'<option value="{self.lyari.pk}" selected>')


class HistoryPaginationTests(HistoryTestBase):

    def test_pages_of_50_keep_the_filters(self):
        zone = make_zone("Busy", "25.100000")
        SeverityChange.objects.bulk_create(
            SeverityChange(
                zone=zone, old_severity="none", new_severity="watch",
                changed_at=local(2026, 12, 1, 0, 0) + timedelta(minutes=i),
            )
            for i in range(60)
        )
        self.client.force_login(self.admin_user)
        first = self.client.get(self.page, {"zone": zone.pk})
        second = self.client.get(self.page, {"zone": zone.pk, "page": 2})
        self.assertEqual(len(first.context["page_obj"]), 50)
        self.assertEqual(len(second.context["page_obj"]), 10)
        self.assertContains(first, f"zone={zone.pk}&amp;page=2")
        self.assertContains(first, "Page 1 of 2")


class ZoneSummaryTests(HistoryTestBase):

    def test_counts_peaks_and_last_change_per_zone(self):
        rows = {row["zone__name"]: row for row in zone_summaries(history_queryset())}
        lyari, korangi = rows["Lyari"], rows["Korangi"]
        self.assertEqual((lyari["total"], lyari["reached_watch"], lyari["reached_warning"], lyari["reached_emergency"]), (3, 1, 1, 0))
        self.assertEqual(lyari["peak"], "warning")
        self.assertEqual(lyari["peak_heat_index"], Decimal("42.50"))
        self.assertEqual(lyari["last_change"], self.c3.changed_at)
        self.assertEqual(korangi["peak"], "emergency")
        self.assertEqual(korangi["peak_label"], "Emergency")

    def test_a_zone_that_only_cooled_down_peaks_at_none(self):
        zone = make_zone("Cool", "25.200000")
        make_change(zone, "warning", "none", local(2026, 11, 2))
        row = [r for r in zone_summaries(history_queryset(zone=zone))][0]
        self.assertEqual(row["peak"], "none")

    def test_summary_respects_the_filters(self):
        rows = zone_summaries(history_queryset(start=date(2026, 11, 4)))
        self.assertEqual([r["zone__name"] for r in rows], ["Lyari"])
        self.assertEqual(rows[0]["total"], 1)

    def test_page_shows_the_summary_table(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(self.page)
        self.assertContains(response, "Zones at a glance")
        self.assertContains(response, "53.00")


class HistoryExportTests(HistoryTestBase):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin_user)

    def read(self, response):
        text = response.content.decode("utf-8")
        self.assertTrue(text.startswith("\ufeff"))
        return list(csv.reader(io.StringIO(text.lstrip("\ufeff"))))

    def test_download_headers(self):
        response = self.client.get(self.export)
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("attachment; filename=\"severity-history-", response["Content-Disposition"])
        self.assertTrue(response["Content-Disposition"].endswith('.csv"'))

    def test_all_rows_with_local_timestamps(self):
        rows = self.read(self.client.get(self.export))
        self.assertEqual(rows[0], ["Zone", "Changed at", "Previous severity", "New severity", "Heat index (C)"])
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[1], ["Lyari", "2026-11-05 20:00:00", "Warning", "None", "30.00"])

    def test_export_uses_the_same_filters_as_the_page(self):
        rows = self.read(self.client.get(self.export, {"zone": self.lyari.pk, "start": "2026-11-03", "end": "2026-11-04"}))
        self.assertEqual(rows[1:], [["Lyari", "2026-11-03 14:00:00", "Watch", "Warning", "42.50"]])

    def test_export_is_not_paginated(self):
        zone = make_zone("Busy", "25.100000")
        SeverityChange.objects.bulk_create(
            SeverityChange(zone=zone, old_severity="none", new_severity="watch", changed_at=local(2026, 12, 1))
            for _ in range(120)
        )
        self.assertEqual(len(self.read(self.client.get(self.export, {"zone": zone.pk}))), 121)

    def test_missing_heat_index_is_an_empty_cell(self):
        zone = make_zone("Manual", "25.300000")
        make_change(zone, "none", "warning", local(2026, 11, 9), heat_index=None)
        rows = self.read(self.client.get(self.export, {"zone": zone.pk}))
        self.assertEqual(rows[1][-1], "")

    def test_zone_names_cannot_run_as_spreadsheet_formulas(self):
        zone = make_zone("=HYPERLINK(\"x\")", "25.400000")
        make_change(zone, "none", "watch", local(2026, 11, 9))
        rows = self.read(self.client.get(self.export, {"zone": zone.pk}))
        self.assertTrue(rows[1][0].startswith("'="))

    def test_non_ascii_names_survive(self):
        zone = make_zone("لیاری", "25.500000")
        make_change(zone, "none", "watch", local(2026, 11, 9))
        self.assertEqual(self.read(self.client.get(self.export, {"zone": zone.pk}))[1][0], "لیاری")

    def test_bad_filters_go_back_to_the_page_with_the_errors(self):
        response = self.client.get(self.export, {"start": "nope"}, follow=True)
        self.assertRedirects(response, f"{self.page}?start=nope")
        self.assertContains(response, "Enter a valid date.")

    def test_page_links_the_export_with_the_current_filters(self):
        response = self.client.get(self.page, {"zone": self.lyari.pk, "page": 1})
        self.assertContains(response, f'href="{self.export}?zone={self.lyari.pk}"')


class FilterFormTests(TestCase):

    def test_empty_form_is_valid(self):
        self.assertTrue(HistoryFilterForm({}).is_valid())
