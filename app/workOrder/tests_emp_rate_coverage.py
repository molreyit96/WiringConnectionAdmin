from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import Client

from mobile.models import DailyMob, DailyMobEmployee
from workOrder.models import Daily, DailyEmployee, Employee, period
from workOrder.tests_emp_rate import EmpRateSnapshotBase
from workOrder.views import _payroll_close_issues
from workOrder.views import update_ptp_Emp as web_update_ptp


class PayrollCloseGuardCoverageTests(EmpRateSnapshotBase):
    """Documents which rows block period closing when emp_rate is missing."""

    def test_hourly_row_with_missing_rate_blocks_close(self):
        DailyEmployee.objects.create(
            DailyID=self.daily,
            EmployeeID=self.emp,
            emp_rate=0,
            regular_hours=8,
        )

        self.assertTrue(_payroll_close_issues(self.per))

    def test_item_based_row_with_missing_rate_does_not_block_close(self):
        DailyEmployee.objects.create(
            DailyID=self.daily,
            EmployeeID=self.emp,
            emp_rate=0,
            regular_hours=8,
            billableHours=False,
        )
        self.add_item(self.daily)

        self.assertEqual(_payroll_close_issues(self.per), [])

    def test_item_based_row_with_valid_rate_does_not_block_close(self):
        DailyEmployee.objects.create(
            DailyID=self.daily,
            EmployeeID=self.emp,
            emp_rate=18.57,
            regular_hours=8,
            billableHours=False,
        )
        self.add_item(self.daily)

        self.assertEqual(_payroll_close_issues(self.per), [])

    def test_row_without_hours_and_items_does_not_block_close(self):
        DailyEmployee.objects.create(
            DailyID=self.daily,
            EmployeeID=self.emp,
            emp_rate=None,
        )

        self.assertEqual(_payroll_close_issues(self.per), [])


class FixEmpRateBackfillGapTests(EmpRateSnapshotBase):
    """Documents that existing backfill modes leave non-billable item rows at 0."""

    def test_billable_live_skips_non_billable_item_rows(self):
        row = DailyEmployee.objects.create(
            DailyID=self.daily,
            EmployeeID=self.emp,
            emp_rate=0,
            regular_hours=8,
            billableHours=False,
        )
        self.add_item(self.daily)

        call_command("fix_emp_rate", "--billable-live", "--apply", stdout=StringIO())

        row.refresh_from_db()
        self.assertEqual(row.emp_rate, 0)
        self.assertEqual(_payroll_close_issues(self.per), [])

    def test_default_backfill_skips_item_rows(self):
        row = DailyEmployee.objects.create(
            DailyID=self.daily,
            EmployeeID=self.emp,
            emp_rate=0,
            regular_hours=8,
            payout=148.56,
        )
        self.add_item(self.daily)

        call_command("fix_emp_rate", "--apply", stdout=StringIO())

        row.refresh_from_db()
        self.assertEqual(row.emp_rate, 0)


class UpdatePtpFallbackPersistenceTests(EmpRateSnapshotBase):
    def test_fallback_rate_is_persisted_to_snapshot(self):
        row = DailyEmployee.objects.create(
            DailyID=self.daily,
            EmployeeID=self.emp,
            emp_rate=None,
            regular_hours=8,
            ot_hour=0,
            double_time=0,
            per_to_pay=100,
        )

        web_update_ptp(self.daily.id, False)

        row.refresh_from_db()
        self.assertAlmostEqual(row.emp_rate, 25.00, places=2)
        self.assertAlmostEqual(row.payout, 200.00, places=2)


class UpdatePtpLocationFallbackTests(EmpRateSnapshotBase):
    def test_fallback_prefers_location_rate(self):
        self.loc.employee_rate = "20.00"
        self.loc.save(update_fields=["employee_rate"])
        row = DailyEmployee.objects.create(
            DailyID=self.daily,
            EmployeeID=self.emp,
            emp_rate=None,
            regular_hours=8,
            ot_hour=0,
            double_time=0,
            per_to_pay=100,
        )

        web_update_ptp(self.daily.id, False)

        row.refresh_from_db()
        self.assertAlmostEqual(row.emp_rate, 20.00, places=2)
        self.assertAlmostEqual(row.payout, 160.00, places=2)


class ApproveTimesheetRateGuardTests(EmpRateSnapshotBase):
    def setUp(self):
        super().setUp()
        self.client = Client()
        self.client.login(username="emp_rate_user", password="testpass123")
        self.daily_mob = DailyMob.objects.create(
            crew=1,
            Location=self.loc,
            Period=self.per,
            day=self.daily.day,
            woID=self.wo,
        )

    def _payload(self):
        return {
            "comments": "",
            "daily_production": "",
            "daily_Status": "1",
            "daily_date": "",
            "daily_zone": "",
            "daily_comments": "",
            "daily_rtb": "",
            "daily_wp": "",
            "daily_cd": "",
            "daily_nfs": "",
            "daily_fd": "",
            "daily_rtb_pep": "",
        }

    def test_approve_blocks_when_snapshot_and_live_rate_are_missing(self):
        no_rate_employee = Employee.objects.create(
            employeeID=6006,
            first_name="No",
            last_name="Rate",
            hourly_rate=None,
            Location=self.loc,
        )
        DailyMobEmployee.objects.create(
            DailyID=self.daily_mob,
            EmployeeID=no_rate_employee,
            emp_rate=0,
            regular_hours=8,
        )

        response = self.client.post(
            "/mobile/approve_timesheet/%s" % self.daily_mob.id,
            self._payload(),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Employees without valid hourly rate")
        self.assertFalse(Daily.objects.filter(mobile_id=self.daily_mob.id).exists())

    def test_approve_backfills_snapshot_from_live_rate(self):
        rate_employee = Employee.objects.create(
            employeeID=7007,
            first_name="Live",
            last_name="Rate",
            hourly_rate="21.50",
            Location=self.loc,
        )
        row = DailyMobEmployee.objects.create(
            DailyID=self.daily_mob,
            EmployeeID=rate_employee,
            emp_rate=0,
            regular_hours=8,
        )

        self.client.post(
            "/mobile/approve_timesheet/%s" % self.daily_mob.id,
            self._payload(),
        )

        row.refresh_from_db()
        self.assertAlmostEqual(row.emp_rate, 21.50, places=2)


    def test_approve_prefers_location_rate_when_snapshot_missing(self):
        self.loc.employee_rate = "20.00"
        self.loc.save(update_fields=["employee_rate"])
        rate_employee = Employee.objects.create(
            employeeID=8008,
            first_name="Location",
            last_name="Rate",
            hourly_rate="21.50",
            Location=self.loc,
        )
        row = DailyMobEmployee.objects.create(
            DailyID=self.daily_mob,
            EmployeeID=rate_employee,
            emp_rate=0,
            regular_hours=8,
        )

        self.client.post(
            "/mobile/approve_timesheet/%s" % self.daily_mob.id,
            self._payload(),
        )

        row.refresh_from_db()
        self.assertAlmostEqual(row.emp_rate, 20.00, places=2)

    def test_approve_does_not_block_item_rows_without_rate(self):
        no_rate_employee = Employee.objects.create(
            employeeID=9009,
            first_name="Item",
            last_name="Worker",
            hourly_rate=None,
            Location=self.loc,
        )
        DailyMobEmployee.objects.create(
            DailyID=self.daily_mob,
            EmployeeID=no_rate_employee,
            emp_rate=0,
            regular_hours=8,
        )
        self.add_mobile_item(self.daily_mob)

        with patch("mobile.views.html_to_pdf_save", return_value=(True, "", "")):
            response = self.client.post(
                "/mobile/approve_timesheet/%s" % self.daily_mob.id,
                self._payload(),
            )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(Daily.objects.filter(mobile_id=self.daily_mob.id).exists())
        copied = DailyEmployee.objects.get(
            DailyID__mobile_id=self.daily_mob.id,
            EmployeeID=no_rate_employee,
        )
        self.assertEqual(copied.emp_rate, 0)


class SnapshotPreservationTests(EmpRateSnapshotBase):
    def test_snapshot_is_not_overwritten_when_location_rate_changes(self):
        self.loc.employee_rate = "25.00"
        self.loc.save()
        row = DailyEmployee.objects.create(
            DailyID=self.daily,
            EmployeeID=self.emp,
            emp_rate=18.57,
            regular_hours=8,
            ot_hour=0,
            double_time=0,
            per_to_pay=100,
        )

        web_update_ptp(self.daily.id, False)

        row.refresh_from_db()
        self.assertAlmostEqual(row.emp_rate, 18.57, places=2)
