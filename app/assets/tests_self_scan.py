import hashlib
import json
import re
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from app.settings import env_flag
from assets import services
from assets.models import (
    Asset,
    AssetAssignment,
    AssetAuditLog,
    AssetCategory,
    AssetVersion,
    CaptureTicket,
    ComputerAssetDetail,
    Warehouse,
)
from assets.tests import reset_seeded_catalogs
from workOrder.models import Employee, Locations


class SelfScanSettingTests(SimpleTestCase):
    def test_self_scan_is_enabled_by_default(self):
        self.assertTrue(settings.ASSETS_SELF_SCAN_ENABLED)

    def test_env_flag_defaults_when_missing_or_blank(self):
        self.assertTrue(env_flag('ASSETS_TEST_FLAG_MISSING', True, environ={}))
        self.assertTrue(env_flag('FLAG', True, environ={'FLAG': ''}))
        self.assertFalse(env_flag('FLAG', False, environ={'FLAG': '  '}))

    def test_env_flag_reads_explicit_values(self):
        for value in ('0', 'false', 'False', 'no', 'off'):
            self.assertFalse(env_flag('FLAG', True, environ={'FLAG': value}), value)
        for value in ('1', 'true', 'yes', 'on'):
            self.assertTrue(env_flag('FLAG', False, environ={'FLAG': value}), value)


class CaptureTicketModelTests(TestCase):
    def setUp(self):
        reset_seeded_catalogs()
        self.user = User.objects.create_user(username='scan-owner', password='test')
        self.location = Locations.objects.create(LocationID=9101, name='Scan Office')
        self.employee = Employee.objects.create(
            employeeID=9101,
            first_name='Scan',
            last_name='Owner',
            Location=self.location,
            user=self.user,
        )
        self.category = AssetCategory.objects.create(
            code='scan-computer',
            name='Scan Computer',
            kind='computer',
        )
        self.warehouse = Warehouse.objects.create(
            code='scan-central',
            name='Scan Central',
            warehouse_type='central',
            is_central=True,
        )
        self.asset = Asset.objects.create(
            category=self.category,
            name='Laptop',
            serial_number='SN-SCAN-1',
            status='assigned',
            current_warehouse=self.warehouse,
        )
        self.assignment = AssetAssignment.objects.create(
            asset=self.asset,
            employee=self.employee,
            location=self.location,
            assigned_at=timezone.now(),
        )

    def create_ticket(self, **overrides):
        values = {
            'user': self.user,
            'asset': self.asset,
            'assignment': self.assignment,
            'token_hash': 'hash-1',
            'expires_at': timezone.now() + timedelta(minutes=30),
        }
        values.update(overrides)
        return CaptureTicket.objects.create(**values)

    def test_ticket_defaults_to_pending_without_result(self):
        ticket = self.create_ticket()
        self.assertEqual(ticket.result, 'pending')
        self.assertIsNone(ticket.used_at)
        self.assertIsNone(ticket.result_code)
        self.assertIsNone(ticket.result_detail)

    def test_ticket_token_hash_is_unique(self):
        self.create_ticket()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_ticket()

    def test_ticket_is_usable_only_when_pending_unused_and_not_expired(self):
        now = timezone.now()
        self.assertTrue(self.create_ticket(token_hash='ok').is_usable(now))
        self.assertFalse(
            self.create_ticket(token_hash='expired', expires_at=now - timedelta(seconds=1)).is_usable(now)
        )
        self.assertFalse(self.create_ticket(token_hash='used', used_at=now).is_usable(now))
        self.assertFalse(self.create_ticket(token_hash='rejected', result='rejected').is_usable(now))
        self.assertFalse(self.create_ticket(token_hash='superseded', result='superseded').is_usable(now))

    def test_self_scan_is_a_valid_capture_and_version_source(self):
        detail = ComputerAssetDetail(asset=self.asset, capture_source='self_scan')
        detail.full_clean()
        version = AssetVersion(
            asset=self.asset,
            version_number=1,
            source='self_scan',
            snapshot={'name': self.asset.name},
        )
        version.full_clean()

    def test_audit_log_accepts_self_scan_entries_linked_to_ticket(self):
        ticket = self.create_ticket()
        for action in ('issue_scan_ticket', 'self_capture'):
            log = AssetAuditLog(
                entity_type='capture_ticket',
                entity_id=str(ticket.pk),
                action=action,
                capture_ticket=ticket,
            )
            log.full_clean(exclude=('user', 'capture_device'))
            log.save()
        self.assertEqual(ticket.audit_logs.count(), 2)


class SelfScanFixtures:
    def setUp(self):
        reset_seeded_catalogs()
        self.location = Locations.objects.create(LocationID=9201, name='Scan Office')
        self.user = User.objects.create_user(username='scan-user', password='test')
        self.employee = Employee.objects.create(
            employeeID=9201,
            first_name='Scan',
            last_name='User',
            Location=self.location,
            user=self.user,
        )
        self.other_user = User.objects.create_user(username='scan-admin', password='test')
        self.other_employee = Employee.objects.create(
            employeeID=9202,
            first_name='Scan',
            last_name='Admin',
            Location=self.location,
            user=self.other_user,
            is_admin=True,
        )
        self.computer = AssetCategory.objects.create(code='ss-computer', name='Computers', kind='computer')
        self.peripheral = AssetCategory.objects.create(code='ss-peripheral', name='Peripherals', kind='peripheral')
        self.warehouse = Warehouse.objects.create(
            code='ss-central',
            name='Central',
            warehouse_type='central',
            is_central=True,
        )
        self.asset, self.assignment = self.assign('Laptop', 'SN-SCAN-1', 'INV-1')

    def assign(self, name, serial, inventory, category=None, employee=None):
        asset = Asset.objects.create(
            category=category or self.computer,
            name=name,
            serial_number=serial,
            inventory_number=inventory,
            status='assigned',
            current_warehouse=self.warehouse,
        )
        assignment = AssetAssignment.objects.create(
            asset=asset,
            employee=employee or self.employee,
            location=self.location,
            assigned_at=timezone.now(),
        )
        return asset, assignment

    def payload(self, **overrides):
        values = {
            'serial_number': 'SN-SCAN-1',
            'hostname': 'WC-LAPTOP-01',
            'os_name': 'Windows 11 Pro',
            'os_version': '10.0.22631',
            'architecture': '64-bit',
            'processor': 'Intel Core i5',
            'cores': 10,
            'threads': 12,
            'ram_total_mb': 16384,
            'disks': [{'model': 'NVMe', 'size_gb': 512}],
            'gpu': 'Intel Iris Xe',
            'mac_addresses': ['AA:BB:CC:DD:EE:FF'],
            'agent_version': 'self-scan-1',
        }
        values.update(overrides)
        return values


class SelfScanServiceTests(SelfScanFixtures, TestCase):
    def issue(self, user=None, assignment=None):
        return services.issue_scan_ticket(user or self.user, assignment or self.assignment)

    def assert_rejected(self, call, code, status):
        with self.assertRaises(services.SelfScanError) as ctx:
            call()
        self.assertEqual(ctx.exception.code, code)
        self.assertEqual(ctx.exception.status, status)
        return ctx.exception

    def denied_logs(self, asset=None):
        return AssetAuditLog.objects.filter(
            entity_type='asset',
            entity_id=str((asset or self.asset).pk),
            action='denied',
        )

    def test_issue_ticket_for_own_assignment(self):
        ticket, token = self.issue()
        self.assertEqual(ticket.token_hash, hashlib.sha256(token.encode('utf-8')).hexdigest())
        self.assertEqual(ticket.result, 'pending')
        self.assertEqual(ticket.asset, self.asset)
        self.assertEqual(ticket.assignment, self.assignment)
        remaining = ticket.expires_at - timezone.now()
        self.assertGreater(remaining, timedelta(minutes=29))
        self.assertLessEqual(remaining, timedelta(minutes=30))
        self.assertTrue(
            AssetAuditLog.objects.filter(action='issue_scan_ticket', capture_ticket=ticket).exists()
        )

    def test_issue_ticket_denied_for_assignment_of_another_employee(self):
        error = self.assert_rejected(lambda: self.issue(user=self.other_user), 'not_eligible', 403)
        self.assertFalse(CaptureTicket.objects.exists())
        self.assertEqual(self.denied_logs().count(), 1)
        self.assertTrue(str(error))

    def test_issue_ticket_denied_for_non_computer_asset(self):
        _, assignment = self.assign('Mouse', 'SN-MOUSE', 'INV-2', category=self.peripheral)
        self.assert_rejected(lambda: self.issue(assignment=assignment), 'not_eligible', 403)

    def test_issue_ticket_denied_for_returned_assignment(self):
        self.assignment.returned_at = timezone.now()
        self.assignment.save()
        self.assert_rejected(self.issue, 'not_eligible', 403)

    def test_issue_ticket_denied_for_user_without_employee(self):
        stranger = User.objects.create_user(username='no-employee', password='test')
        self.assert_rejected(lambda: self.issue(user=stranger), 'no_employee', 403)

    def test_issue_ticket_rate_limit(self):
        for _ in range(services.SELF_SCAN_TICKETS_PER_HOUR):
            ticket, _ = self.issue()
            services.cancel_scan_ticket(self.user, ticket)
        self.assert_rejected(self.issue, 'rate_limited', 429)
        self.assertEqual(CaptureTicket.objects.count(), services.SELF_SCAN_TICKETS_PER_HOUR)

    def test_issue_ticket_refused_while_scan_pending(self):
        first, _ = self.issue()
        error = self.assert_rejected(self.issue, 'scan_in_progress', 409)
        self.assertIn('cancel', str(error))
        first.refresh_from_db()
        self.assertEqual(first.result, 'pending')
        self.assertEqual(CaptureTicket.objects.count(), 1)
        self.assertTrue(self.denied_logs().filter(after__code='scan_in_progress').exists())

    def test_issue_ticket_after_pending_expired_marks_it_expired(self):
        first, _ = self.issue()
        CaptureTicket.objects.filter(pk=first.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        second, _ = self.issue()
        first.refresh_from_db()
        self.assertEqual(first.result, 'expired')
        self.assertEqual(second.result, 'pending')

    def test_cancel_ticket_allows_new_ticket(self):
        first, _ = self.issue()
        services.cancel_scan_ticket(self.user, first)
        first.refresh_from_db()
        self.assertEqual(first.result, 'cancelled')
        self.assertTrue(
            AssetAuditLog.objects.filter(action='cancel_scan_ticket', capture_ticket=first).exists()
        )
        second, _ = self.issue()
        self.assertEqual(second.result, 'pending')

    def test_cancelled_ticket_cannot_capture(self):
        ticket, token = self.issue()
        services.cancel_scan_ticket(self.user, ticket)
        error = self.assert_rejected(
            lambda: services.self_scan_capture(token, self.payload()),
            'ticket_cancelled',
            401,
        )
        self.assertIn('cancelled', str(error))
        ticket.refresh_from_db()
        self.assertEqual(ticket.result, 'cancelled')

    def test_cancel_finished_ticket_is_refused(self):
        ticket, token = self.issue()
        services.self_scan_capture(token, self.payload())
        ticket.refresh_from_db()
        self.assert_rejected(lambda: services.cancel_scan_ticket(self.user, ticket), 'not_pending', 409)
        ticket.refresh_from_db()
        self.assertEqual(ticket.result, 'captured')

    def test_cancel_ticket_of_another_user_is_refused(self):
        ticket, _ = self.issue()
        self.assert_rejected(lambda: services.cancel_scan_ticket(self.other_user, ticket), 'not_found', 404)

    @override_settings(ASSETS_SELF_SCAN_ENABLED=False)
    def test_issue_ticket_disabled(self):
        self.assert_rejected(self.issue, 'disabled', 404)

    def test_capture_updates_technical_sheet(self):
        ticket, token = self.issue()
        asset, result = services.self_scan_capture(token, self.payload())
        self.assertEqual(asset, self.asset)
        detail = ComputerAssetDetail.objects.get(asset=self.asset)
        self.assertEqual(detail.capture_source, 'self_scan')
        self.assertEqual(detail.hostname, 'WC-LAPTOP-01')
        self.assertEqual(detail.ram_total_mb, 16384)
        self.assertEqual(detail.detected_serial_number, 'SN-SCAN-1')
        self.assertIn('hostname', result['updated_fields'])
        self.assertEqual(result['missing_fields'], [])
        self.assertTrue(AssetVersion.objects.filter(asset=self.asset, source='self_scan').exists())
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='asset',
                entity_id=str(self.asset.pk),
                action='self_capture',
                capture_ticket=ticket,
            ).exists()
        )
        ticket.refresh_from_db()
        self.assertEqual(ticket.result, 'captured')
        self.assertIsNotNone(ticket.used_at)

    def test_capture_does_not_erase_existing_values(self):
        ComputerAssetDetail.objects.create(asset=self.asset, gpu='NVIDIA RTX', hostname='OLD-NAME')
        _, token = self.issue()
        services.self_scan_capture(token, self.payload(gpu='', disks=[]))
        detail = ComputerAssetDetail.objects.get(asset=self.asset)
        self.assertEqual(detail.gpu, 'NVIDIA RTX')
        self.assertEqual(detail.hostname, 'WC-LAPTOP-01')

    def test_capture_never_changes_asset_identity_or_assignment(self):
        _, token = self.issue()
        services.self_scan_capture(token, self.payload(serial_number='sn-scan-1'))
        self.asset.refresh_from_db()
        self.assignment.refresh_from_db()
        self.assertEqual(self.asset.serial_number, 'SN-SCAN-1')
        self.assertEqual(self.asset.inventory_number, 'INV-1')
        self.assertEqual(self.asset.status, 'assigned')
        self.assertEqual(self.asset.current_warehouse, self.warehouse)
        self.assertIsNone(self.assignment.returned_at)
        self.assertEqual(Asset.objects.count(), 1)

    def test_capture_matches_serial_ignoring_case_and_spaces(self):
        _, token = self.issue()
        services.self_scan_capture(token, self.payload(serial_number=' sn-scan-1 '))
        self.assertTrue(ComputerAssetDetail.objects.filter(asset=self.asset).exists())

    def test_capture_rejects_used_ticket(self):
        _, token = self.issue()
        services.self_scan_capture(token, self.payload())
        self.assert_rejected(lambda: services.self_scan_capture(token, self.payload()), 'ticket_used', 401)

    def test_capture_rejects_expired_ticket(self):
        ticket, token = self.issue()
        CaptureTicket.objects.filter(pk=ticket.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assert_rejected(lambda: services.self_scan_capture(token, self.payload()), 'ticket_expired', 401)
        ticket.refresh_from_db()
        self.assertEqual(ticket.result, 'expired')

    def test_capture_rejects_unknown_ticket(self):
        self.assert_rejected(lambda: services.self_scan_capture('not-a-ticket', self.payload()), 'invalid_ticket', 401)
        self.assert_rejected(lambda: services.self_scan_capture('', self.payload()), 'invalid_ticket', 401)

    def test_capture_rejects_serial_mismatch_with_both_serials(self):
        ticket, token = self.issue()
        error = self.assert_rejected(
            lambda: services.self_scan_capture(token, self.payload(serial_number='OTHER-PC-99')),
            'serial_mismatch',
            403,
        )
        self.assertIn('OTHER-PC-99', str(error))
        self.assertIn('SN-SCAN-1', str(error))
        self.assertFalse(ComputerAssetDetail.objects.filter(asset=self.asset).exists())
        ticket.refresh_from_db()
        self.assertEqual(ticket.result, 'rejected')
        self.assertEqual(ticket.result_code, 'serial_mismatch')
        self.assertEqual(ticket.result_detail, str(error))
        self.assertIsNotNone(ticket.used_at)
        log = self.denied_logs().get()
        self.assertEqual(log.capture_ticket, ticket)
        self.assertEqual(log.reason, str(error))

    def test_capture_rejects_generic_serial(self):
        _, token = self.issue()
        self.assert_rejected(
            lambda: services.self_scan_capture(token, self.payload(serial_number='To be filled by O.E.M.')),
            'serial_generic',
            403,
        )

    def test_capture_rejects_missing_detected_serial(self):
        _, token = self.issue()
        self.assert_rejected(
            lambda: services.self_scan_capture(token, self.payload(serial_number='')),
            'serial_generic',
            403,
        )

    def test_capture_rejects_asset_without_registered_serial(self):
        asset, assignment = self.assign('Desktop', '', 'INV-3')
        _, token = self.issue(assignment=assignment)
        self.assert_rejected(lambda: services.self_scan_capture(token, self.payload()), 'serial_missing', 403)
        self.assertEqual(self.denied_logs(asset).count(), 1)

    def test_capture_rejects_other_asset_id(self):
        other, _ = self.assign('Other laptop', 'SN-OTHER', 'INV-4', employee=self.other_employee)
        _, token = self.issue()
        self.assert_rejected(
            lambda: services.self_scan_capture(token, self.payload(asset_id=other.pk)),
            'asset_mismatch',
            400,
        )

    def test_capture_rejects_inventory_and_cost_fields(self):
        _, token = self.issue()
        self.assert_rejected(
            lambda: services.self_scan_capture(token, self.payload(inventory_number='X', cost='1')),
            'invalid_payload',
            400,
        )

    def test_capture_rejects_when_assignment_returned_after_issue(self):
        _, token = self.issue()
        self.assignment.returned_at = timezone.now()
        self.assignment.save()
        self.assert_rejected(lambda: services.self_scan_capture(token, self.payload()), 'assignment_inactive', 403)

    def test_capture_rejects_when_user_deactivated_after_issue(self):
        _, token = self.issue()
        self.employee.is_active = False
        self.employee.save()
        self.assert_rejected(lambda: services.self_scan_capture(token, self.payload()), 'assignment_inactive', 403)

    def test_capture_disabled(self):
        _, token = self.issue()
        with override_settings(ASSETS_SELF_SCAN_ENABLED=False):
            self.assert_rejected(lambda: services.self_scan_capture(token, self.payload()), 'disabled', 404)


class SelfScanViewTests(SelfScanFixtures, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)
        self.scan_url = reverse('assets:my_asset_scan', args=[self.assignment.pk])
        self.api_url = reverse('assets:api_self_scan')

    def request_scan(self, assignment=None, **extra):
        url = reverse('assets:my_asset_scan', args=[(assignment or self.assignment).pk])
        return self.client.post(url, **extra)

    def token_from(self, response):
        match = re.search(r"\$token = '([A-Za-z0-9_-]+)'", response.content.decode('ascii'))
        self.assertIsNotNone(match)
        return match.group(1)

    def status_of(self, ticket_id, client=None):
        url = reverse('assets:my_asset_scan_status', args=[ticket_id])
        return (client or self.client).get(url)

    def post_capture(self, token, payload):
        return self.client.post(
            self.api_url,
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )

    def test_my_assets_shows_scan_button_only_for_eligible_rows(self):
        self.assign('Mouse', 'SN-MOUSE', 'INV-2', category=self.peripheral)
        response = self.client.get(reverse('assets:my_assets'))
        self.assertContains(response, self.scan_url)
        self.assertContains(response, '>Scan this computer</button>', count=1)

    @override_settings(ASSETS_SELF_SCAN_ENABLED=False)
    def test_my_assets_hides_scan_button_when_disabled(self):
        response = self.client.get(reverse('assets:my_assets'))
        self.assertNotContains(response, 'Scan this computer')

    def test_scan_requires_post(self):
        self.assertEqual(self.client.get(self.scan_url).status_code, 405)

    def test_scan_downloads_windows_script_with_single_use_token(self):
        response = self.request_scan()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response['Content-Disposition'],
            f'attachment; filename="scan-{self.asset.pk}.cmd"',
        )
        ticket = CaptureTicket.objects.get()
        self.assertEqual(response['X-Scan-Ticket-Id'], str(ticket.pk))
        self.assertEqual(
            response['X-Scan-Status-Url'],
            reverse('assets:my_asset_scan_status', args=[ticket.pk]),
        )
        body = response.content.decode('ascii')
        self.assertIn('\r\n', body)
        self.assertNotIn('\n', body.replace('\r\n', ''))
        self.assertIn('http://testserver/assets/api/self-scan/', body)
        self.assertIn(f'$assetId = {self.asset.pk}', body)
        token = self.token_from(response)
        self.assertEqual(ticket.token_hash, hashlib.sha256(token.encode()).hexdigest())

    def test_scan_of_foreign_assignment_returns_json_error(self):
        _, foreign = self.assign('Desk PC', 'SN-OTHER', 'INV-3', employee=self.other_employee)
        response = self.request_scan(foreign, HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()['error_code'], 'not_eligible')
        self.assertFalse(CaptureTicket.objects.exists())

    def test_scan_error_without_json_redirects_with_message(self):
        _, foreign = self.assign('Desk PC', 'SN-OTHER', 'INV-3', employee=self.other_employee)
        response = self.request_scan(foreign, follow=True)
        self.assertRedirects(response, reverse('assets:my_assets'))
        self.assertContains(response, 'currently assigned to you')

    def test_status_is_pending_until_the_script_runs(self):
        response = self.request_scan()
        ticket_id = response['X-Scan-Ticket-Id']
        data = self.status_of(ticket_id).json()
        self.assertEqual(data['status'], 'pending')
        self.assertIsNone(data['error_code'])
        self.assertTrue(data['expires_at'])

    def test_status_of_another_users_ticket_is_404(self):
        ticket_id = self.request_scan()['X-Scan-Ticket-Id']
        self.client.force_login(self.other_user)
        self.assertEqual(self.status_of(ticket_id).status_code, 404)

    def test_status_requires_login(self):
        ticket_id = self.request_scan()['X-Scan-Ticket-Id']
        self.client.logout()
        self.assertEqual(self.status_of(ticket_id).status_code, 302)

    def test_status_reports_expired_pending_ticket(self):
        ticket_id = self.request_scan()['X-Scan-Ticket-Id']
        CaptureTicket.objects.filter(pk=ticket_id).update(expires_at=timezone.now() - timedelta(minutes=1))
        self.assertEqual(self.status_of(ticket_id).json()['status'], 'expired')

    def test_api_capture_success_is_reported_by_status(self):
        response = self.request_scan()
        token = self.token_from(response)
        result = self.post_capture(token, self.payload(asset_id=self.asset.pk))
        self.assertEqual(result.status_code, 200)
        data = result.json()
        self.assertEqual(data['asset_id'], self.asset.pk)
        self.assertIsNone(data['error_code'])
        self.assertIn('hostname', data['updated_fields'])
        status = self.status_of(response['X-Scan-Ticket-Id']).json()
        self.assertEqual(status['status'], 'captured')
        self.assertIn('hostname', status['updated_fields'])

    def test_api_serial_mismatch_shows_both_serials(self):
        response = self.request_scan()
        result = self.post_capture(self.token_from(response), self.payload(serial_number='SN-WRONG'))
        self.assertEqual(result.status_code, 403)
        data = result.json()
        self.assertEqual(data['error_code'], 'serial_mismatch')
        self.assertIn('SN-WRONG', data['error'])
        self.assertIn('SN-SCAN-1', data['error'])
        status = self.status_of(response['X-Scan-Ticket-Id']).json()
        self.assertEqual(status['status'], 'rejected')
        self.assertEqual(status['error_code'], 'serial_mismatch')
        self.assertEqual(status['message'], data['error'])

    def test_api_without_token_is_401(self):
        result = self.client.post(self.api_url, data='{}', content_type='application/json')
        self.assertEqual(result.status_code, 401)
        self.assertEqual(result.json()['error_code'], 'invalid_ticket')

    def test_api_invalid_json_consumes_ticket(self):
        response = self.request_scan()
        result = self.client.post(
            self.api_url,
            data='not json',
            content_type='application/json',
            HTTP_AUTHORIZATION=f'Bearer {self.token_from(response)}',
        )
        self.assertEqual(result.status_code, 400)
        self.assertEqual(result.json()['error_code'], 'invalid_payload')
        self.assertEqual(CaptureTicket.objects.get().result, 'rejected')

    def test_api_is_csrf_exempt(self):
        client = self.client_class(enforce_csrf_checks=True)
        client.force_login(self.user)
        token = self.token_from(self.request_scan())
        result = client.post(
            self.api_url,
            data=json.dumps(self.payload()),
            content_type='application/json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )
        self.assertEqual(result.status_code, 200)

    @override_settings(ASSETS_SELF_SCAN_ENABLED=False)
    def test_endpoints_return_404_when_disabled(self):
        self.assertEqual(self.request_scan().status_code, 404)
        self.assertEqual(self.post_capture('anything', self.payload()).status_code, 404)


    def test_my_assets_links_scan_to_technical_tab_of_asset(self):
        response = self.client.get(reverse('assets:my_assets'))
        detail = reverse('assets:asset_detail', args=[self.asset.pk]) + '?tab=technical'
        self.assertContains(response, f'data-detail-url="{detail}"')
        self.assertContains(response, 'id="scanCompletedModal"')

    def test_asset_detail_opens_technical_tab_on_request(self):
        url = reverse('assets:asset_detail', args=[self.asset.pk])
        default = self.client.get(url)
        self.assertContains(default, 'class="tab-pane fade show active" id="general-pane"')
        technical = self.client.get(url + '?tab=technical')
        self.assertEqual(technical.status_code, 200)
        self.assertContains(technical, 'class="tab-pane fade show active" id="technical-pane"')
        self.assertNotContains(technical, 'class="tab-pane fade show active" id="general-pane"')

    def test_status_of_serial_mismatch_separates_serials_and_hint(self):
        response = self.request_scan()
        self.post_capture(self.token_from(response), self.payload(serial_number=' sn-wrong '))
        status = self.status_of(response['X-Scan-Ticket-Id']).json()
        self.assertEqual(status['serials'], {'detected': 'sn-wrong', 'registered': 'SN-SCAN-1'})
        self.assertEqual(
            status['hint'],
            'Run the scan on your assigned computer or ask an administrator to check the registered serial number.',
        )

    def test_status_of_generic_serial_has_only_detected_serial(self):
        response = self.request_scan()
        self.post_capture(self.token_from(response), self.payload(serial_number='Default string'))
        status = self.status_of(response['X-Scan-Ticket-Id']).json()
        self.assertEqual(status['error_code'], 'serial_generic')
        self.assertEqual(status['serials'], {'detected': 'Default string', 'registered': None})
        self.assertEqual(status['hint'], 'Ask an administrator to check this computer.')

    def test_status_without_serial_problem_has_no_serials(self):
        response = self.request_scan()
        status = self.status_of(response['X-Scan-Ticket-Id']).json()
        self.assertIsNone(status['serials'])
        self.assertIsNone(status['hint'])

    def test_my_assets_includes_failure_modal(self):
        response = self.client.get(reverse('assets:my_assets'))
        self.assertContains(response, 'id="scanFailedModal"')

    def cancel_url(self, ticket_id):
        return reverse('assets:my_asset_scan_cancel', args=[ticket_id])

    def test_cancel_endpoint_returns_cancelled_status(self):
        ticket_id = self.request_scan()['X-Scan-Ticket-Id']
        response = self.client.post(self.cancel_url(ticket_id), HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'cancelled')
        self.assertEqual(self.request_scan().status_code, 200)

    def test_cancel_endpoint_requires_post_and_owner(self):
        ticket_id = self.request_scan()['X-Scan-Ticket-Id']
        self.assertEqual(self.client.get(self.cancel_url(ticket_id)).status_code, 405)
        self.client.force_login(self.other_user)
        self.assertEqual(self.client.post(self.cancel_url(ticket_id)).status_code, 404)

    def test_second_scan_request_while_pending_returns_409(self):
        self.request_scan()
        response = self.request_scan(HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()['error_code'], 'scan_in_progress')

    def test_my_assets_shows_waiting_state_for_pending_ticket(self):
        ticket_id = self.request_scan()['X-Scan-Ticket-Id']
        response = self.client.get(reverse('assets:my_assets'))
        self.assertContains(response, 'Waiting for scan…')
        self.assertContains(response, f'data-cancel-url="{self.cancel_url(ticket_id)}"')
        self.assertContains(response, 'aria-live="polite"')


    def detail(self, client=None):
        url = reverse('assets:asset_detail', args=[self.asset.pk]) + '?tab=technical'
        return (client or self.client).get(url)

    def test_detail_points_assigned_user_to_self_scan(self):
        response = self.detail()
        self.assertNotContains(response, 'Get System Data')
        self.assertNotContains(response, 'id="captureHelpModal"')
        self.assertNotContains(response, 'Use the agent')
        self.assertContains(response, f'href="{reverse("assets:my_assets")}"')
        self.assertContains(response, 'Scan this computer')

    @override_settings(ASSETS_SELF_SCAN_ENABLED=False)
    def test_detail_hides_self_scan_hint_when_disabled(self):
        response = self.detail()
        self.assertNotContains(response, 'Get System Data')
        self.assertNotContains(response, 'Scan this computer')

    def test_detail_keeps_agent_help_for_admin(self):
        self.client.force_login(self.other_user)
        response = self.detail()
        self.assertContains(response, 'Get System Data')
        self.assertContains(response, 'id="captureHelpModal"')
        self.assertNotContains(response, 'Scan this computer')
