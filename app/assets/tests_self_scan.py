import hashlib
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase, override_settings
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


class SelfScanServiceTests(TestCase):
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
            self.issue()
        self.assert_rejected(self.issue, 'rate_limited', 429)
        self.assertEqual(CaptureTicket.objects.count(), services.SELF_SCAN_TICKETS_PER_HOUR)

    def test_new_ticket_supersedes_pending_ticket(self):
        first, _ = self.issue()
        second, _ = self.issue()
        first.refresh_from_db()
        self.assertEqual(first.result, 'superseded')
        self.assertEqual(second.result, 'pending')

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
