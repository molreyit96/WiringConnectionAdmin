from datetime import date, datetime

from django.contrib.auth.models import User
from django.test import TestCase

from workOrder.models import Employee, Locations, period, workOrder
from .models import DailyMob, DailyMobEmployee, DailyMobStatusAudit


class SendPayrollStatusGuardTests(TestCase):
    """send_payroll must only (re)send Draft (1) or Rejected (5) dailies."""

    def setUp(self):
        self.user = User.objects.create_user(username='tester', password='x')
        self.client.force_login(self.user)

        self.location = Locations.objects.create(LocationID=1, name='Loc 1')
        self.period = period.objects.create(
            periodID=1,
            periodYear=2026,
            fromDate=date(2026, 8, 24),
            toDate=date(2026, 9, 6),
            payDate=date(2026, 9, 11),
            status=1,
        )

    def _make_daily(self, status, crew):
        return DailyMob.objects.create(
            crew=crew,
            Location=self.location,
            Period=self.period,
            day=date(2026, 8, 27),
            Status=status,
            created_by='tester',
            created_date=datetime.now(),
        )

    def test_approved_daily_is_not_reverted_to_sent(self):
        daily = self._make_daily(status=4, crew=1)
        daily.approved_by = 'sup'
        daily.approved_date = datetime.now()
        daily.save()

        self.client.get('/mobile/send_payroll/{}/1'.format(daily.id))

        daily.refresh_from_db()
        self.assertEqual(daily.Status, 4)
        self.assertEqual(daily.approved_by, 'sup')

    def test_rejected_daily_can_be_resent(self):
        daily = self._make_daily(status=5, crew=2)
        self.client.get('/mobile/send_payroll/{}/1'.format(daily.id))
        daily.refresh_from_db()
        self.assertEqual(daily.Status, 2)

    def test_draft_daily_can_be_sent(self):
        daily = self._make_daily(status=1, crew=3)
        self.client.get('/mobile/send_payroll/{}/1'.format(daily.id))
        daily.refresh_from_db()
        self.assertEqual(daily.Status, 2)

    def test_deleted_and_pending_are_blocked(self):
        for status, crew in ((6, 4), (3, 5)):
            daily = self._make_daily(status=status, crew=crew)
            self.client.get('/mobile/send_payroll/{}/1'.format(daily.id))
            daily.refresh_from_db()
            self.assertEqual(daily.Status, status)


class DailyMobStatusAuditTests(TestCase):
    """The DB trigger records every status transition, with the app user when known."""

    def setUp(self):
        self.user = User.objects.create_user(username='tester', password='x')
        self.client.force_login(self.user)

        self.location = Locations.objects.create(LocationID=1, name='Loc 1')
        self.period = period.objects.create(
            periodID=1,
            periodYear=2026,
            fromDate=date(2026, 8, 24),
            toDate=date(2026, 9, 6),
            payDate=date(2026, 9, 11),
            status=1,
        )

    def _make_daily(self, status, crew):
        return DailyMob.objects.create(
            crew=crew,
            Location=self.location,
            Period=self.period,
            day=date(2026, 8, 27),
            Status=status,
            created_by='tester',
            created_date=datetime.now(),
        )

    def test_insert_and_app_status_change_are_audited_with_app_user(self):
        daily = self._make_daily(status=1, crew=1)

        self.client.get('/mobile/send_payroll/{}/1'.format(daily.id))

        rows = list(
            DailyMobStatusAudit.objects.filter(dailymob_id=daily.id).order_by('id')
        )
        self.assertGreaterEqual(len(rows), 2)

        insert_row = rows[0]
        self.assertEqual(insert_row.operation, 'INSERT')
        self.assertEqual(insert_row.new_status, 1)

        change_row = rows[-1]
        self.assertEqual(change_row.operation, 'UPDATE')
        self.assertEqual(change_row.old_status, 1)
        self.assertEqual(change_row.new_status, 2)
        self.assertEqual(change_row.app_user, 'tester')

    def test_direct_orm_change_has_no_app_user(self):
        daily = self._make_daily(status=1, crew=2)

        daily.Status = 4
        daily.save()

        row = DailyMobStatusAudit.objects.filter(
            dailymob_id=daily.id, new_status=4
        ).order_by('-id').first()
        self.assertIsNotNone(row)
        self.assertEqual(row.old_status, 1)
        self.assertIsNone(row.app_user)
        self.assertIsNotNone(row.db_user)


class SupervisorListDraftResendTests(TestCase):
    """Super admins can resend forgotten drafts (1 -> 2) from supervisor_list."""

    def setUp(self):
        self.user = User.objects.create_user(username='admin', password='x', is_staff=True)
        self.emp = Employee.objects.create(
            employeeID=1,
            first_name='Super',
            last_name='Admin',
            user=self.user,
            is_superAdmin=True,
        )
        self.client.force_login(self.user)

        self.location = Locations.objects.create(LocationID=1, name='Loc 1')
        self.emp.Location = self.location
        self.emp.save()
        self.period = period.objects.create(
            periodID=1,
            periodYear=2026,
            fromDate=date(2026, 8, 24),
            toDate=date(2026, 9, 6),
            payDate=date(2026, 9, 11),
            status=1,
        )
        self.wo = workOrder.objects.create(prismID='P1', workOrderId='WO1', PO='PO1')

    def _make_daily(self, status, crew, period_obj=None):
        return DailyMob.objects.create(
            crew=crew,
            Location=self.location,
            Period=period_obj or self.period,
            day=date(2026, 8, 27),
            Status=status,
            created_by='admin',
            created_date=datetime.now(),
            woID=self.wo,
            supervisor='1',
        )

    def _resend(self, daily):
        return self.client.post(
            '/mobile/supervisor_list/', {'send_draft_id': str(daily.id)}
        )

    def test_super_admin_can_send_a_complete_draft(self):
        daily = self._make_daily(status=1, crew=1)
        DailyMobEmployee.objects.create(DailyID=daily, EmployeeID=self.emp)

        response = self._resend(daily)

        self.assertEqual(response.status_code, 302)
        daily.refresh_from_db()
        self.assertEqual(daily.Status, 2)
        self.assertIsNotNone(daily.send_date)

        row = DailyMobStatusAudit.objects.filter(
            dailymob_id=daily.id, new_status=2
        ).order_by('-id').first()
        self.assertIsNotNone(row)
        self.assertEqual(row.old_status, 1)
        self.assertEqual(row.app_user, 'admin')

    def test_incomplete_draft_is_not_sent(self):
        daily = self._make_daily(status=1, crew=2)

        response = self._resend(daily)

        self.assertEqual(response.status_code, 302)
        daily.refresh_from_db()
        self.assertEqual(daily.Status, 1)
        self.assertIsNone(daily.send_date)

    def test_only_draft_is_sent(self):
        for status, crew in ((2, 3), (3, 4), (4, 5), (5, 6), (6, 7)):
            daily = self._make_daily(status=status, crew=crew)
            DailyMobEmployee.objects.create(DailyID=daily, EmployeeID=self.emp)

            self._resend(daily)

            daily.refresh_from_db()
            self.assertEqual(daily.Status, status)

    def test_non_super_admin_is_forbidden(self):
        user = User.objects.create_user(username='tech', password='x')
        Employee.objects.create(
            employeeID=2,
            first_name='Tech',
            last_name='User',
            user=user,
            Location=self.location,
        )
        self.client.force_login(user)
        daily = self._make_daily(status=1, crew=8)
        DailyMobEmployee.objects.create(DailyID=daily, EmployeeID=self.emp)

        response = self._resend(daily)

        self.assertEqual(response.status_code, 403)
        daily.refresh_from_db()
        self.assertEqual(daily.Status, 1)

    def test_closed_period_blocks_resend(self):
        closed = period.objects.create(
            periodID=2,
            periodYear=2026,
            fromDate=date(2026, 7, 1),
            toDate=date(2026, 7, 14),
            payDate=date(2026, 7, 20),
            status=3,
        )
        daily = self._make_daily(status=1, crew=9, period_obj=closed)
        DailyMobEmployee.objects.create(DailyID=daily, EmployeeID=self.emp)

        response = self._resend(daily)

        self.assertEqual(response.status_code, 403)
        daily.refresh_from_db()
        self.assertEqual(daily.Status, 1)

    def test_existing_filter_post_still_works(self):
        response = self.client.post(
            '/mobile/supervisor_list/',
            {'status': '0', 'location': '0', 'emp': '0'},
        )
        self.assertEqual(response.status_code, 200)

    def test_super_admin_sees_send_button_for_draft(self):
        daily = self._make_daily(status=1, crew=10)
        DailyMobEmployee.objects.create(DailyID=daily, EmployeeID=self.emp)

        response = self.client.get('/mobile/supervisor_list/')

        self.assertContains(
            response, 'name="send_draft_id" value="{}"'.format(daily.id)
        )
        self.assertContains(response, 'There are no items in this daily')
        self.assertContains(
            response, 'Are you sure you want to send this daily for approval?'
        )
