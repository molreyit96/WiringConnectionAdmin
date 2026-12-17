from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from app.settings import env_flag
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
