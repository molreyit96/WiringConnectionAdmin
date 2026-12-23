from datetime import timedelta

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from assets.models import (
    Asset,
    AssetAssignment,
    AssetCategory,
    AssetTransfer,
    CaptureTicket,
    ComputerAssetDetail,
    InventoryCodeSettings,
    Warehouse,
)
from assets.tests import reset_seeded_catalogs
from workOrder.models import Employee, Locations


class RegisterScanModelTests(TestCase):
    def setUp(self):
        reset_seeded_catalogs()
        self.location = Locations.objects.create(LocationID=9401, name='Register Office')
        self.user = User.objects.create_user(username='reg-user', password='test')
        self.employee = Employee.objects.create(
            employeeID=9401,
            first_name='Reg',
            last_name='User',
            Location=self.location,
            user=self.user,
        )
        self.other_user = User.objects.create_user(username='reg-other', password='test')
        self.other_employee = Employee.objects.create(
            employeeID=9402,
            first_name='Reg',
            last_name='Other',
            Location=self.location,
            user=self.other_user,
        )
        categoria = AssetCategory.objects.create(
            code='reg-computer',
            name='Register Computer',
            kind='computer',
        )
        bodega = Warehouse.objects.create(
            code='reg-central',
            name='Register Central',
            warehouse_type='central',
            is_central=True,
        )
        self.asset = Asset.objects.create(
            category=categoria,
            name='Laptop',
            serial_number='SN-REG-1',
            current_warehouse=bodega,
            status='assigned',
        )

    def _assignment(self, employee, **extra):
        valores = {
            'asset': self.asset,
            'employee': employee,
            'location': self.location,
            'assigned_at': timezone.now(),
        }
        valores.update(extra)
        return AssetAssignment.objects.create(**valores)

    def _ticket(self, **extra):
        valores = {
            'user': self.user,
            'token_hash': f'hash-{CaptureTicket.objects.count()}',
            'expires_at': timezone.now() + timedelta(minutes=30),
        }
        valores.update(extra)
        return CaptureTicket.objects.create(**valores)

    def test_assignment_location_can_be_pending(self):
        asignacion = self._assignment(self.employee, location=None)
        asignacion.refresh_from_db()
        self.assertIsNone(asignacion.location)

    def test_computer_detail_device_type_and_peripherals(self):
        detalle = ComputerAssetDetail.objects.create(asset=self.asset)
        self.assertIsNone(detalle.device_type)
        self.assertEqual(detalle.peripherals, [])
        detalle.device_type = 'laptop'
        detalle.peripherals = [{'type': 'monitor', 'name': 'Dell P2419H'}]
        detalle.save()
        detalle.refresh_from_db()
        self.assertEqual(detalle.get_device_type_display(), 'Laptop')
        self.assertEqual(detalle.peripherals[0]['type'], 'monitor')

    def test_ticket_purpose_defaults_to_self_scan(self):
        asignacion = self._assignment(self.employee)
        ticket = self._ticket(asset=self.asset, assignment=asignacion)
        self.assertEqual(ticket.purpose, 'self_scan')
        self.assertEqual(ticket.pending_payload, {})

    def test_self_scan_ticket_requires_asset_and_assignment(self):
        asignacion = self._assignment(self.employee)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self._ticket(asset=self.asset)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self._ticket(assignment=asignacion)

    def test_register_ticket_without_asset(self):
        ticket = self._ticket(purpose='register')
        self.assertIsNone(ticket.asset)
        self.assertTrue(ticket.is_usable(timezone.now()))
        self.assertIn('Register', str(ticket))

    def test_ticket_awaiting_confirmation_until_expiry(self):
        ticket = self._ticket(
            purpose='register',
            asset=self.asset,
            result='awaiting_confirmation',
            pending_payload={'serial_number': 'SN-REG-1'},
        )
        ahora = timezone.now()
        self.assertTrue(ticket.is_awaiting_confirmation(ahora))
        self.assertFalse(ticket.is_usable(ahora))
        self.assertFalse(ticket.is_awaiting_confirmation(ahora + timedelta(minutes=31)))

    def test_transfer_dispute_window(self):
        anterior = self._assignment(self.other_employee, returned_at=timezone.now())
        nueva = self._assignment(self.employee)
        traslado = AssetTransfer.objects.create(
            asset=self.asset,
            from_assignment=anterior,
            to_assignment=nueva,
            transferred_at=timezone.now(),
        )
        self.assertEqual(traslado.status, 'completed')
        self.assertEqual(traslado.dispute_deadline(), traslado.transferred_at + timedelta(days=7))
        self.assertTrue(traslado.can_be_disputed(traslado.transferred_at + timedelta(days=6)))
        self.assertFalse(traslado.can_be_disputed(traslado.transferred_at + timedelta(days=7)))
        traslado.status = 'disputed'
        self.assertFalse(traslado.can_be_disputed(traslado.transferred_at))

    def test_inventory_code_settings_load_is_single_row(self):
        configuracion = InventoryCodeSettings.load()
        self.assertFalse(configuracion.enabled)
        self.assertEqual(configuracion.next_number, 1)
        configuracion.prefix = 'WC-'
        configuracion.save()
        self.assertEqual(InventoryCodeSettings.load().prefix, 'WC-')
        self.assertEqual(InventoryCodeSettings.objects.count(), 1)

    def test_inventory_code_format(self):
        configuracion = InventoryCodeSettings(prefix='WC-', number_length=5)
        self.assertEqual(configuracion.format_code(1), 'WC-00001')
        self.assertEqual(configuracion.format_code(123456), 'WC-123456')
        self.assertEqual(InventoryCodeSettings(prefix='', number_length=3).format_code(7), '007')

    def test_inventory_code_settings_reject_zero_values(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                InventoryCodeSettings.objects.create(number_length=0)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                InventoryCodeSettings.objects.create(next_number=0)
