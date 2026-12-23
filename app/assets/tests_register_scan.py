import hashlib
import json
import os
import re
from datetime import timedelta
from unittest import mock

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from assets import register_scan_script, selectors, services
from assets.models import (
    Asset,
    AssetAssignment,
    AssetAuditLog,
    AssetCategory,
    AssetTransfer,
    AssetVersion,
    CaptureTicket,
    ComputerAssetDetail,
    ComputerSoftware,
    InventoryCodeSettings,
    Warehouse,
    WarehouseMovement,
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


class RegisterScanFixtures:
    def setUp(self):
        reset_seeded_catalogs()
        self.location = Locations.objects.create(LocationID=9411, name='Scan North')
        self.other_location = Locations.objects.create(LocationID=9412, name='Scan South')
        self.user = User.objects.create_user(username='scan-b', password='test')
        self.employee = Employee.objects.create(
            employeeID=9411,
            first_name='Bea',
            last_name='Scanner',
            Location=self.location,
            user=self.user,
        )
        self.owner_user = User.objects.create_user(username='scan-a', password='test')
        self.owner = Employee.objects.create(
            employeeID=9412,
            first_name='Ana',
            last_name='Owner',
            Location=self.other_location,
            user=self.owner_user,
        )
        self.computer = AssetCategory.objects.create(
            code='COMPUTER',
            name='Computers',
            kind='computer',
            requires_serial=True,
            requires_inventory_number=True,
        )
        self.peripheral = AssetCategory.objects.create(
            code='reg-peripheral',
            name='Peripherals',
            kind='peripheral',
        )
        self.central = Warehouse.objects.create(
            code='reg-central',
            name='Central',
            warehouse_type='central',
            is_central=True,
        )
        self.discontinued = Warehouse.objects.create(
            code='reg-discontinued',
            name='Discontinued',
            warehouse_type='discontinued',
        )

    def payload(self, **cambios):
        valores = {
            'serial_number': 'SN-NEW-1',
            'hostname': 'WC-NEW-01',
            'os_name': 'Windows 11 Pro',
            'processor': 'Intel Core i5',
            'ram_total_mb': 16384,
            'agent_version': 'register-scan-1.0',
            'is_virtual_machine': False,
            'device_type': 'laptop',
            'peripherals': [
                {'kind': 'monitor', 'name': 'Dell P2419H', 'manufacturer': 'DEL', 'serial_number': 'MON-1'},
            ],
            'software': [{'name': 'Google Chrome', 'version': '120.0'}],
        }
        valores.update(cambios)
        return valores

    def asset(self, serial='SN-OLD-1', category=None, **cambios):
        valores = {
            'category': category or self.computer,
            'name': f'Laptop {serial}',
            'serial_number': serial,
            'inventory_number': f'INV-{serial}',
            'current_warehouse': self.central,
            'status': 'available',
        }
        valores.update(cambios)
        return Asset.objects.create(**valores)

    def assign(self, asset, employee, location=None):
        asignacion = AssetAssignment.objects.create(
            asset=asset,
            employee=employee,
            location=location or employee.Location,
            assigned_at=timezone.now() - timedelta(days=10),
        )
        asset.status = 'assigned'
        asset.save(update_fields=('status',))
        return asignacion

    def issue(self, user=None):
        return services.issue_register_ticket(user or self.user, ownership_confirmed=True)

    def scan(self, **cambios):
        _, token = self.issue()
        return services.register_scan_capture(token, self.payload(**cambios))

    def assert_rejected(self, call, code, status):
        with self.assertRaises(services.SelfScanError) as ctx:
            call()
        self.assertEqual(ctx.exception.code, code)
        self.assertEqual(ctx.exception.status, status)
        return ctx.exception

    def active_assignment(self, asset):
        return AssetAssignment.objects.get(asset=asset, returned_at__isnull=True)


class RegisterScanServiceTests(RegisterScanFixtures, TestCase):
    def test_issue_requires_ownership_confirmation(self):
        self.assert_rejected(
            lambda: services.issue_register_ticket(self.user, ownership_confirmed=False),
            'ownership_not_confirmed',
            400,
        )
        self.assertFalse(CaptureTicket.objects.exists())

    def test_issue_creates_register_ticket_without_asset(self):
        ticket, token = self.issue()
        self.assertEqual(ticket.purpose, 'register')
        self.assertIsNone(ticket.asset_id)
        self.assertIsNone(ticket.assignment_id)
        self.assertEqual(ticket.result, 'pending')
        self.assertNotEqual(ticket.token_hash, token)
        log = AssetAuditLog.objects.get(action='issue_scan_ticket', capture_ticket=ticket)
        self.assertEqual(log.entity_type, 'capture_ticket')
        self.assertTrue(log.after['ownership_confirmed'])

    def test_issue_requires_active_employee(self):
        sin_empleado = User.objects.create_user(username='scan-none', password='test')
        self.assert_rejected(lambda: self.issue(sin_empleado), 'no_employee', 403)

    def test_issue_refused_while_register_ticket_pending(self):
        self.issue()
        self.assert_rejected(self.issue, 'scan_in_progress', 409)

    def test_issue_after_expired_ticket_marks_it_expired(self):
        ticket, _ = self.issue()
        CaptureTicket.objects.filter(pk=ticket.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        self.issue()
        ticket.refresh_from_db()
        self.assertEqual(ticket.result, 'expired')

    def test_issue_rate_limit(self):
        for _ in range(services.SELF_SCAN_TICKETS_PER_HOUR):
            ticket, _ = self.issue()
            CaptureTicket.objects.filter(pk=ticket.pk).update(result='cancelled')
        self.assert_rejected(self.issue, 'rate_limited', 429)

    @override_settings(ASSETS_SELF_SCAN_ENABLED=False)
    def test_issue_disabled(self):
        self.assert_rejected(self.issue, 'disabled', 404)

    def test_unregistered_serial_creates_and_assigns_pending_review(self):
        outcome, asset, info = self.scan()
        self.assertEqual(outcome, 'registered')
        asset.refresh_from_db()
        self.assertEqual(asset.category, self.computer)
        self.assertEqual(asset.current_warehouse, self.central)
        self.assertEqual(asset.serial_number, 'SN-NEW-1')
        self.assertEqual(asset.inventory_number, '')
        self.assertTrue(asset.needs_review)
        self.assertEqual(asset.status, 'assigned')
        asignacion = self.active_assignment(asset)
        self.assertEqual(asignacion.employee, self.employee)
        self.assertEqual(asignacion.location, self.location)
        self.assertEqual(asignacion.assigned_by, self.user)
        detalle = ComputerAssetDetail.objects.get(asset=asset)
        self.assertEqual(detalle.hostname, 'WC-NEW-01')
        self.assertEqual(detalle.device_type, 'laptop')
        self.assertEqual(detalle.peripherals[0]['name'], 'Dell P2419H')
        self.assertEqual(detalle.capture_source, 'self_scan')
        self.assertTrue(ComputerSoftware.objects.filter(asset=asset, name='Google Chrome').exists())
        self.assertEqual(
            list(WarehouseMovement.objects.filter(asset=asset).values_list('movement_type', flat=True).order_by('id')),
            ['entry', 'exit'],
        )
        self.assertTrue(AssetVersion.objects.filter(asset=asset, source='self_scan').exists())
        self.assertTrue(AssetAuditLog.objects.filter(entity_type='asset', entity_id=str(asset.pk), action='create').exists())
        self.assertTrue(AssetAuditLog.objects.filter(entity_type='assignment', entity_id=str(asignacion.pk), action='assign').exists())
        ticket = CaptureTicket.objects.get(purpose='register')
        self.assertEqual(ticket.result, 'captured')
        self.assertEqual(ticket.asset, asset)
        self.assertEqual(ticket.assignment, asignacion)
        self.assertIsNone(info['alert'])

    def test_unregistered_serial_without_location_is_pending_location(self):
        self.employee.Location = None
        self.employee.save(update_fields=('Location',))
        _, asset, _ = self.scan()
        self.assertIsNone(self.active_assignment(asset).location)

    def test_inactive_employee_location_is_pending_location(self):
        self.location.is_active = False
        self.location.save(update_fields=('is_active',))
        _, asset, _ = self.scan()
        self.assertIsNone(self.active_assignment(asset).location)

    def test_unknown_device_type_is_stored_as_other(self):
        _, asset, _ = self.scan(device_type='spaceship')
        self.assertEqual(ComputerAssetDetail.objects.get(asset=asset).device_type, 'other')

    def test_serial_matches_ignoring_case_and_spaces(self):
        existente = self.asset('SN-OLD-1')
        outcome, asset, _ = self.scan(serial_number='  sn-old-1 ')
        self.assertEqual(outcome, 'assigned')
        self.assertEqual(asset.pk, existente.pk)
        self.assertEqual(Asset.objects.count(), 1)

    def test_registered_unassigned_asset_is_assigned(self):
        existente = self.asset('SN-OLD-1', inventory_number='WC-00010')
        outcome, asset, info = self.scan(serial_number='SN-OLD-1')
        self.assertEqual(outcome, 'assigned')
        asset.refresh_from_db()
        self.assertEqual(asset.status, 'assigned')
        self.assertEqual(asset.inventory_number, 'WC-00010')
        self.assertFalse(asset.needs_review)
        self.assertEqual(self.active_assignment(existente).employee, self.employee)
        self.assertEqual(ComputerAssetDetail.objects.get(asset=asset).hostname, 'WC-NEW-01')
        self.assertIsNone(info['alert'])

    def test_agent_draft_pending_review_is_assigned_and_keeps_flag(self):
        borrador = self.asset('SN-OLD-1', inventory_number='', needs_review=True)
        outcome, _, _ = self.scan(serial_number='SN-OLD-1')
        self.assertEqual(outcome, 'assigned')
        borrador.refresh_from_db()
        self.assertTrue(borrador.needs_review)
        self.assertEqual(borrador.status, 'assigned')

    def test_retired_discontinued_and_maintenance_are_assigned_with_alert(self):
        for estado, bodega in (
            ('retired', self.discontinued),
            ('discontinued', self.discontinued),
            ('maintenance', self.central),
        ):
            with self.subTest(estado=estado):
                existente = self.asset(f'SN-{estado}', status=estado, current_warehouse=bodega)
                outcome, asset, info = self.scan(serial_number=f'SN-{estado}')
                self.assertEqual(outcome, 'assigned')
                asset.refresh_from_db()
                self.assertEqual(asset.status, 'assigned')
                self.assertEqual(info['alert'], estado)
                self.assertEqual(self.active_assignment(existente).employee, self.employee)
                alerta = AssetAuditLog.objects.get(
                    entity_type='asset',
                    entity_id=str(asset.pk),
                    action='scan_alert',
                )
                self.assertEqual(alerta.before['status'], estado)
                CaptureTicket.objects.update(result='captured')
                AssetAssignment.objects.filter(asset=asset).update(returned_at=timezone.now())

    def test_inactive_asset_is_reactivated_and_assigned_with_alert(self):
        existente = self.asset('SN-OLD-1', is_active=False)
        outcome, asset, info = self.scan(serial_number='SN-OLD-1')
        self.assertEqual(outcome, 'assigned')
        existente.refresh_from_db()
        self.assertTrue(existente.is_active)
        self.assertEqual(existente.status, 'assigned')
        self.assertEqual(info['alert'], 'inactive')
        alerta = AssetAuditLog.objects.get(entity_id=str(asset.pk), action='scan_alert')
        self.assertFalse(alerta.before['is_active'])

    def test_own_asset_updates_technical_sheet_only(self):
        propio = self.asset('SN-OLD-1')
        asignacion = self.assign(propio, self.employee)
        ComputerAssetDetail.objects.create(asset=propio, hostname='OLD-HOST', gpu='Intel UHD')
        outcome, asset, _ = self.scan(serial_number='SN-OLD-1')
        self.assertEqual(outcome, 'updated')
        detalle = ComputerAssetDetail.objects.get(asset=propio)
        self.assertEqual(detalle.hostname, 'WC-NEW-01')
        self.assertEqual(detalle.gpu, 'Intel UHD')
        self.assertEqual(self.active_assignment(propio), asignacion)
        self.assertEqual(AssetAssignment.objects.filter(asset=propio).count(), 1)
        ticket = CaptureTicket.objects.get(purpose='register')
        self.assertEqual(ticket.result, 'captured')
        self.assertEqual(ticket.asset, propio)
        self.assertEqual(ticket.assignment, asignacion)

    def test_own_asset_ignores_limit_of_three(self):
        for numero in range(3):
            self.assign(self.asset(f'SN-OWN-{numero}'), self.employee)
        outcome, _, _ = self.scan(serial_number='SN-OWN-0')
        self.assertEqual(outcome, 'updated')

    def test_rejects_virtual_machine(self):
        _, token = self.issue()
        self.assert_rejected(
            lambda: services.register_scan_capture(token, self.payload(is_virtual_machine=True)),
            'virtual_machine',
            403,
        )
        self.assertFalse(Asset.objects.exists())
        ticket = CaptureTicket.objects.get()
        self.assertEqual(ticket.result, 'rejected')
        self.assertEqual(ticket.result_code, 'virtual_machine')
        self.assertTrue(AssetAuditLog.objects.filter(action='denied', capture_ticket=ticket).exists())

    def test_rejects_generic_or_empty_serial(self):
        for serial in ('To be filled by O.E.M.', '', '0000000'):
            with self.subTest(serial=serial):
                _, token = self.issue()
                self.assert_rejected(
                    lambda: services.register_scan_capture(token, self.payload(serial_number=serial)),
                    'serial_generic',
                    403,
                )
        self.assertFalse(Asset.objects.exists())

    def test_rejects_fourth_computer_or_tablet(self):
        tablet = AssetCategory.objects.create(code='reg-tablet', name='Tablets', kind='tablet')
        self.assign(self.asset('SN-A'), self.employee)
        self.assign(self.asset('SN-B'), self.employee)
        self.assign(self.asset('SN-C', category=tablet), self.employee)
        _, token = self.issue()
        self.assert_rejected(
            lambda: services.register_scan_capture(token, self.payload()),
            'asset_limit',
            403,
        )
        self.assertFalse(Asset.objects.filter(serial_number='SN-NEW-1').exists())

    def test_limit_does_not_count_other_kinds(self):
        for numero in range(3):
            self.assign(self.asset(f'SN-P{numero}', category=self.peripheral), self.employee)
        outcome, _, _ = self.scan()
        self.assertEqual(outcome, 'registered')

    def test_rejects_serial_of_non_computer_asset(self):
        self.asset('SN-OLD-1', category=self.peripheral)
        _, token = self.issue()
        self.assert_rejected(
            lambda: services.register_scan_capture(token, self.payload(serial_number='SN-OLD-1')),
            'not_a_computer',
            403,
        )

    def test_rejects_asset_id_and_inventory_fields(self):
        for campo, valor in (('asset_id', 5), ('inventory_number', 'WC-1'), ('acquisition_cost', 10)):
            with self.subTest(campo=campo):
                _, token = self.issue()
                self.assert_rejected(
                    lambda: services.register_scan_capture(token, self.payload(**{campo: valor})),
                    'invalid_payload',
                    400,
                )
        self.assertFalse(Asset.objects.exists())

    def test_rejects_used_or_unknown_ticket(self):
        _, token = self.issue()
        services.register_scan_capture(token, self.payload())
        self.assert_rejected(lambda: services.register_scan_capture(token, self.payload()), 'ticket_used', 401)
        self.assert_rejected(lambda: services.register_scan_capture('nope', self.payload()), 'invalid_ticket', 401)

    def test_self_scan_ticket_cannot_register(self):
        propio = self.asset('SN-OLD-1')
        asignacion = self.assign(propio, self.employee)
        _, token = services.issue_scan_ticket(self.user, asignacion)
        self.assert_rejected(
            lambda: services.register_scan_capture(token, self.payload()),
            'invalid_ticket',
            401,
        )

    def test_rejects_when_user_deactivated_after_issue(self):
        _, token = self.issue()
        self.user.is_active = False
        self.user.save(update_fields=('is_active',))
        self.assert_rejected(
            lambda: services.register_scan_capture(token, self.payload()),
            'no_employee',
            403,
        )

    def test_asset_of_other_user_waits_for_confirmation(self):
        ajeno = self.asset('SN-OLD-1')
        asignacion_a = self.assign(ajeno, self.owner)
        outcome, asset, info = self.scan(serial_number='SN-OLD-1')
        self.assertEqual(outcome, 'awaiting_confirmation')
        self.assertEqual(info['current_holder'], 'Ana Owner')
        ticket = CaptureTicket.objects.get(purpose='register')
        self.assertEqual(ticket.result, 'awaiting_confirmation')
        self.assertEqual(ticket.asset, ajeno)
        self.assertEqual(ticket.assignment, asignacion_a)
        self.assertEqual(ticket.pending_payload['serial_number'], 'SN-OLD-1')
        self.assertEqual(self.active_assignment(ajeno), asignacion_a)
        self.assertFalse(AssetTransfer.objects.exists())
        self.assertFalse(ComputerAssetDetail.objects.filter(asset=ajeno).exists())

    def test_confirm_transfer_moves_assignment_across_locations(self):
        ajeno = self.asset('SN-OLD-1')
        asignacion_a = self.assign(ajeno, self.owner)
        self.scan(serial_number='SN-OLD-1')
        ticket = CaptureTicket.objects.get(purpose='register')
        traslado = services.confirm_scan_transfer(self.user, ticket)
        asignacion_a.refresh_from_db()
        self.assertIsNotNone(asignacion_a.returned_at)
        self.assertEqual(asignacion_a.final_status, 'assigned')
        nueva = self.active_assignment(ajeno)
        self.assertEqual(nueva.employee, self.employee)
        self.assertEqual(nueva.location, self.location)
        self.assertEqual(traslado.from_assignment, asignacion_a)
        self.assertEqual(traslado.to_assignment, nueva)
        self.assertEqual(traslado.ticket, ticket)
        self.assertEqual(traslado.status, 'completed')
        self.assertEqual(ComputerAssetDetail.objects.get(asset=ajeno).hostname, 'WC-NEW-01')
        ticket.refresh_from_db()
        self.assertEqual(ticket.result, 'captured')
        self.assertEqual(ticket.assignment, nueva)
        self.assertEqual(ticket.pending_payload, {})
        self.assertTrue(
            AssetAuditLog.objects.filter(entity_type='transfer', entity_id=str(traslado.pk), action='transfer').exists()
        )
        self.assertTrue(
            AssetAuditLog.objects.filter(entity_type='assignment', entity_id=str(asignacion_a.pk), action='unassign').exists()
        )

    def test_confirm_expired_transfer_discards_it(self):
        ajeno = self.asset('SN-OLD-1')
        asignacion_a = self.assign(ajeno, self.owner)
        self.scan(serial_number='SN-OLD-1')
        ticket = CaptureTicket.objects.get(purpose='register')
        CaptureTicket.objects.filter(pk=ticket.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        ticket.refresh_from_db()
        self.assert_rejected(lambda: services.confirm_scan_transfer(self.user, ticket), 'ticket_expired', 409)
        ticket.refresh_from_db()
        self.assertEqual(ticket.result, 'expired')
        self.assertEqual(ticket.pending_payload, {})
        self.assertEqual(self.active_assignment(ajeno), asignacion_a)
        self.assertFalse(AssetTransfer.objects.exists())

    def test_confirm_refused_when_holder_changed(self):
        ajeno = self.asset('SN-OLD-1')
        asignacion_a = self.assign(ajeno, self.owner)
        self.scan(serial_number='SN-OLD-1')
        ticket = CaptureTicket.objects.get(purpose='register')
        asignacion_a.returned_at = timezone.now()
        asignacion_a.save(update_fields=('returned_at',))
        ajeno.status = 'available'
        ajeno.save(update_fields=('status',))
        self.assert_rejected(lambda: services.confirm_scan_transfer(self.user, ticket), 'transfer_changed', 409)
        self.assertFalse(AssetTransfer.objects.exists())
        self.assertFalse(AssetAssignment.objects.filter(asset=ajeno, returned_at__isnull=True).exists())

    def test_confirm_rechecks_limit_of_three(self):
        ajeno = self.asset('SN-OLD-1')
        self.assign(ajeno, self.owner)
        self.scan(serial_number='SN-OLD-1')
        ticket = CaptureTicket.objects.get(purpose='register')
        for numero in range(3):
            self.assign(self.asset(f'SN-X{numero}'), self.employee)
        self.assert_rejected(lambda: services.confirm_scan_transfer(self.user, ticket), 'asset_limit', 403)
        self.assertFalse(AssetTransfer.objects.exists())

    def test_confirm_by_other_user_is_refused(self):
        ajeno = self.asset('SN-OLD-1')
        self.assign(ajeno, self.owner)
        self.scan(serial_number='SN-OLD-1')
        ticket = CaptureTicket.objects.get(purpose='register')
        self.assert_rejected(lambda: services.confirm_scan_transfer(self.owner_user, ticket), 'not_found', 404)

    def test_confirm_twice_is_refused(self):
        ajeno = self.asset('SN-OLD-1')
        self.assign(ajeno, self.owner)
        self.scan(serial_number='SN-OLD-1')
        ticket = CaptureTicket.objects.get(purpose='register')
        services.confirm_scan_transfer(self.user, ticket)
        ticket.refresh_from_db()
        self.assert_rejected(lambda: services.confirm_scan_transfer(self.user, ticket), 'not_awaiting', 409)
        self.assertEqual(AssetTransfer.objects.count(), 1)

    def test_declining_transfer_changes_nothing(self):
        ajeno = self.asset('SN-OLD-1')
        asignacion_a = self.assign(ajeno, self.owner)
        self.scan(serial_number='SN-OLD-1')
        ticket = CaptureTicket.objects.get(purpose='register')
        services.cancel_scan_ticket(self.user, ticket)
        ticket.refresh_from_db()
        self.assertEqual(ticket.result, 'cancelled')
        self.assertEqual(ticket.pending_payload, {})
        self.assertEqual(self.active_assignment(ajeno), asignacion_a)
        self.assertFalse(AssetTransfer.objects.exists())
        self.issue()

    def test_cancel_pending_register_ticket(self):
        ticket, token = self.issue()
        services.cancel_scan_ticket(self.user, ticket)
        self.assert_rejected(
            lambda: services.register_scan_capture(token, self.payload()),
            'ticket_cancelled',
            401,
        )
        self.assertFalse(Asset.objects.exists())

    def test_peripherals_are_sanitized(self):
        perifericos = [{'kind': 'mouse', 'name': 'x' * 500}, 'basura', {'name': ''}]
        _, asset, _ = self.scan(peripherals=perifericos)
        guardados = ComputerAssetDetail.objects.get(asset=asset).peripherals
        self.assertEqual(len(guardados), 1)
        self.assertEqual(guardados[0]['kind'], 'mouse')
        self.assertLessEqual(len(guardados[0]['name']), 200)


class RegisterScanViewTests(RegisterScanFixtures, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)
        self.download_url = reverse('assets:my_asset_register_scan')
        self.api_url = reverse('assets:api_register_scan')

    def download(self, confirmado=True, **extra):
        datos = {'ownership_confirmed': '1'} if confirmado else {}
        return self.client.post(self.download_url, datos, **extra)

    def token_from(self, response):
        match = re.search(r"\$token = '([A-Za-z0-9_-]+)'", response.content.decode('ascii'))
        self.assertIsNotNone(match)
        return match.group(1)

    def post_capture(self, token, payload, client=None):
        return (client or self.client).post(
            self.api_url,
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )

    def capture(self, **cambios):
        return self.post_capture(self.token_from(self.download()), self.payload(**cambios))

    def test_download_requires_post(self):
        self.assertEqual(self.client.get(self.download_url).status_code, 405)

    def test_download_requires_login(self):
        self.client.logout()
        self.assertEqual(self.download().status_code, 302)
        self.assertFalse(CaptureTicket.objects.exists())

    def test_download_returns_register_script_with_single_use_token(self):
        response = self.download()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Disposition'], 'attachment; filename="register-scan.cmd"')
        self.assertEqual(response['Cache-Control'], 'no-store')
        ticket = CaptureTicket.objects.get()
        self.assertEqual(ticket.purpose, 'register')
        self.assertEqual(response['X-Scan-Ticket-Id'], str(ticket.pk))
        self.assertEqual(
            response['X-Scan-Status-Url'],
            reverse('assets:my_asset_scan_status', args=[ticket.pk]),
        )
        self.assertEqual(
            response['X-Scan-Cancel-Url'],
            reverse('assets:my_asset_scan_cancel', args=[ticket.pk]),
        )
        body = response.content.decode('ascii')
        self.assertNotIn('\n', body.replace('\r\n', ''))
        self.assertIn('http://testserver/assets/api/register-scan/', body)
        self.assertIn("$agentVersion = 'register-scan-1.1'", body)
        self.assertIn(register_scan_script.OWNERSHIP_WARNING, body)
        self.assertIn('$assetId = $null', body)
        self.assertIn("$data.Remove('asset_id')", body)
        token = self.token_from(response)
        self.assertEqual(ticket.token_hash, hashlib.sha256(token.encode()).hexdigest())

    def test_download_without_ownership_returns_json_error(self):
        response = self.download(confirmado=False, HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error_code'], 'ownership_not_confirmed')
        self.assertFalse(CaptureTicket.objects.exists())
        self.assertTrue(
            AssetAuditLog.objects.filter(action='denied', after__code='ownership_not_confirmed').exists()
        )

    def test_download_without_ownership_redirects_with_message(self):
        response = self.download(confirmado=False, follow=True)
        self.assertRedirects(response, reverse('assets:my_assets'))
        self.assertContains(response, 'company property')

    def test_second_download_while_pending_is_refused(self):
        self.download()
        response = self.download(HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()['error_code'], 'scan_in_progress')
        self.assertEqual(CaptureTicket.objects.count(), 1)

    def test_build_script_rejects_unsafe_token(self):
        with self.assertRaises(ValueError):
            register_scan_script.build_register_script('http://testserver/', "x'; Remove-Item")

    def test_api_registers_new_computer(self):
        response = self.capture()
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'registered')
        self.assertIsNone(data['error_code'])
        self.assertIsNone(data['current_holder'])
        asset = Asset.objects.get(pk=data['asset_id'])
        self.assertEqual(asset.serial_number, 'SN-NEW-1')
        self.assertEqual(self.active_assignment(asset).employee, self.employee)
        self.assertEqual(CaptureTicket.objects.get().result, 'captured')

    def test_api_updates_computer_already_assigned_to_user(self):
        existente = self.asset()
        self.assign(existente, self.employee)
        data = self.capture(serial_number='SN-OLD-1').json()
        self.assertEqual(data['status'], 'updated')
        self.assertEqual(data['asset_id'], existente.pk)
        self.assertIn('hostname', data['updated_fields'])

    def test_api_assigns_retired_computer_with_alert(self):
        existente = self.asset(status='retired', current_warehouse=self.discontinued)
        data = self.capture(serial_number='SN-OLD-1').json()
        self.assertEqual(data['status'], 'assigned')
        self.assertEqual(data['alert'], 'retired')
        self.assertEqual(self.active_assignment(existente).employee, self.employee)

    def test_api_waits_for_transfer_confirmation(self):
        existente = self.asset()
        anterior = self.assign(existente, self.owner)
        response = self.capture(serial_number='SN-OLD-1')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'awaiting_confirmation')
        self.assertEqual(data['current_holder'], 'Ana Owner')
        self.assertEqual(self.active_assignment(existente), anterior)
        self.assertEqual(CaptureTicket.objects.get().result, 'awaiting_confirmation')

    def test_api_rejects_virtual_machine(self):
        response = self.capture(is_virtual_machine=True)
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertEqual(data['error_code'], 'virtual_machine')
        self.assertEqual(data['errors'], [data['error']])
        self.assertFalse(Asset.objects.exists())

    def test_api_rejects_payload_with_asset_id(self):
        response = self.capture(asset_id=1)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error_code'], 'invalid_payload')
        self.assertFalse(Asset.objects.exists())

    def test_api_without_token_is_401(self):
        response = self.client.post(self.api_url, data='{}', content_type='application/json')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()['error_code'], 'invalid_ticket')

    def test_api_ticket_is_single_use(self):
        token = self.token_from(self.download())
        self.assertEqual(self.post_capture(token, self.payload()).status_code, 200)
        response = self.post_capture(token, self.payload())
        self.assertEqual(response.status_code, 401)
        self.assertEqual(Asset.objects.count(), 1)

    def test_api_invalid_json_consumes_ticket(self):
        response = self.client.post(
            self.api_url,
            data='not json',
            content_type='application/json',
            HTTP_AUTHORIZATION=f'Bearer {self.token_from(self.download())}',
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error_code'], 'invalid_payload')
        self.assertEqual(CaptureTicket.objects.get().result, 'rejected')

    def test_api_is_csrf_exempt(self):
        token = self.token_from(self.download())
        client = self.client_class(enforce_csrf_checks=True)
        self.assertEqual(self.post_capture(token, self.payload(), client=client).status_code, 200)

    def test_api_requires_post(self):
        self.assertEqual(self.client.get(self.api_url).status_code, 405)

    @override_settings(ASSETS_SELF_SCAN_ENABLED=False)
    def test_endpoints_return_404_when_disabled(self):
        self.assertEqual(self.download().status_code, 404)
        self.assertEqual(self.post_capture('anything', self.payload()).status_code, 404)


class TransferDisputeFixtures(RegisterScanFixtures):
    def transfer(self, serial='SN-OLD-1'):
        ajeno = self.asset(serial)
        self.assign(ajeno, self.owner)
        self.scan(serial_number=serial)
        ticket = CaptureTicket.objects.get(purpose='register', asset=ajeno)
        return services.confirm_scan_transfer(self.user, ticket)


class TransferDisputeServiceTests(TransferDisputeFixtures, TestCase):
    def test_previous_holder_can_dispute(self):
        traslado = self.transfer()
        disputado = services.dispute_transfer(self.owner_user, traslado, '  It is still   on my desk ')
        self.assertEqual(disputado.status, 'disputed')
        self.assertEqual(disputado.disputed_by, self.owner_user)
        self.assertIsNotNone(disputado.disputed_at)
        self.assertEqual(disputado.dispute_reason, 'It is still on my desk')
        self.assertEqual(self.active_assignment(traslado.asset), traslado.to_assignment)
        log = AssetAuditLog.objects.get(entity_type='transfer', entity_id=str(traslado.pk), action='dispute_transfer')
        self.assertEqual(log.before['status'], 'completed')
        self.assertEqual(log.after['status'], 'disputed')

    def test_dispute_requires_reason(self):
        traslado = self.transfer()
        with self.assertRaises(services.AssetValidationError):
            services.dispute_transfer(self.owner_user, traslado, '   ')
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'completed')

    def test_dispute_reason_is_limited(self):
        traslado = self.transfer()
        with self.assertRaises(services.AssetValidationError):
            services.dispute_transfer(self.owner_user, traslado, 'x' * 501)

    def test_new_holder_cannot_dispute(self):
        traslado = self.transfer()
        with self.assertRaises(services.AssetPermissionDenied):
            services.dispute_transfer(self.user, traslado, 'Not mine')
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'completed')
        self.assertTrue(
            AssetAuditLog.objects.filter(entity_type='transfer', entity_id=str(traslado.pk), action='denied').exists()
        )

    def test_dispute_after_seven_days_is_refused(self):
        traslado = self.transfer()
        AssetTransfer.objects.filter(pk=traslado.pk).update(transferred_at=timezone.now() - timedelta(days=7, seconds=1))
        traslado.refresh_from_db()
        with self.assertRaises(services.AssetValidationError) as ctx:
            services.dispute_transfer(self.owner_user, traslado, 'Too late')
        self.assertIn('7-day', str(ctx.exception))
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'completed')
        self.assertTrue(
            AssetAuditLog.objects.filter(entity_type='transfer', entity_id=str(traslado.pk), action='denied').exists()
        )

    def test_dispute_twice_is_refused(self):
        traslado = self.transfer()
        services.dispute_transfer(self.owner_user, traslado, 'First')
        with self.assertRaises(services.AssetValidationError):
            services.dispute_transfer(self.owner_user, traslado, 'Second')
        traslado.refresh_from_db()
        self.assertEqual(traslado.dispute_reason, 'First')


class RegisterScanStatusTests(TransferDisputeFixtures, TestCase):
    def ticket(self):
        return CaptureTicket.objects.filter(purpose='register').latest('id')

    def test_pending_register_ticket(self):
        ticket, _ = self.issue()
        estado = selectors.scan_ticket_status(ticket)
        self.assertEqual(estado['purpose'], 'register')
        self.assertEqual(estado['status'], 'pending')
        self.assertFalse(estado['finished'])

    def test_awaiting_confirmation_shows_holder_and_keeps_waiting(self):
        self.assign(self.asset(), self.owner)
        self.scan(serial_number='SN-OLD-1')
        estado = selectors.scan_ticket_status(self.ticket())
        self.assertEqual(estado['status'], 'awaiting_confirmation')
        self.assertEqual(estado['current_holder'], 'Ana Owner')
        self.assertIn('Ana Owner', estado['message'])
        self.assertFalse(estado['finished'])
        self.assertGreater(estado['seconds_left'], 0)

    def test_awaiting_confirmation_expires(self):
        self.assign(self.asset(), self.owner)
        self.scan(serial_number='SN-OLD-1')
        ticket = self.ticket()
        CaptureTicket.objects.filter(pk=ticket.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        ticket.refresh_from_db()
        estado = selectors.scan_ticket_status(ticket)
        self.assertEqual(estado['status'], 'expired')
        self.assertTrue(estado['finished'])
        self.assertIn('expired', estado['message'])
        self.assertIsNone(estado['current_holder'])

    def test_captured_register_ticket_reports_outcome(self):
        self.scan()
        ticket = self.ticket()
        self.assertEqual(ticket.result_code, 'registered')
        estado = selectors.scan_ticket_status(ticket)
        self.assertEqual(estado['status'], 'captured')
        self.assertIsNone(estado['error_code'])
        self.assertEqual(estado['outcome'], 'registered')
        self.assertIn('registered', estado['message'])
        self.assertEqual(estado['asset_name'], Asset.objects.get().name)

    def test_confirmed_transfer_reports_transferred(self):
        traslado = self.transfer()
        estado = selectors.scan_ticket_status(traslado.ticket)
        self.assertEqual(estado['outcome'], 'transferred')
        self.assertIn('transferred to you', estado['message'])

    def test_open_register_ticket(self):
        self.assertIsNone(selectors.open_register_ticket(self.user))
        ticket, _ = self.issue()
        self.assertEqual(selectors.open_register_ticket(self.user), ticket)
        services.cancel_scan_ticket(self.user, ticket)
        self.assertIsNone(selectors.open_register_ticket(self.user))

    def test_transfers_from_employee_within_window(self):
        reciente = self.transfer()
        viejo = self.transfer('SN-OLD-2')
        AssetTransfer.objects.filter(pk=viejo.pk).update(transferred_at=timezone.now() - timedelta(days=8))
        filas = selectors.transfers_from_employee(self.owner)
        self.assertEqual([fila['transfer'] for fila in filas], [reciente])
        self.assertTrue(filas[0]['can_dispute'])
        self.assertEqual(filas[0]['to_name'], 'Bea Scanner')
        self.assertEqual(selectors.transfers_from_employee(self.employee), [])

    def test_self_scan_rows_ignore_register_tickets(self):
        traslado = self.transfer()
        self.assertEqual(selectors.latest_scan_tickets(self.user, [traslado.asset_id]), {})


class RegisterScanScreenTests(TransferDisputeFixtures, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def awaiting(self):
        self.assign(self.asset(), self.owner)
        self.scan(serial_number='SN-OLD-1')
        return CaptureTicket.objects.get(purpose='register')

    def confirm(self, ticket, **extra):
        return self.client.post(reverse('assets:my_asset_scan_confirm', args=[ticket.pk]), **extra)

    def test_my_assets_shows_scan_a_computer(self):
        response = self.client.get(reverse('assets:my_assets'))
        self.assertContains(response, 'Scan a computer')
        self.assertContains(response, reverse('assets:my_asset_register_scan'))
        self.assertContains(response, 'name="ownership_confirmed"')

    @override_settings(ASSETS_SELF_SCAN_ENABLED=False)
    def test_my_assets_hides_scan_a_computer_when_disabled(self):
        self.assertNotContains(self.client.get(reverse('assets:my_assets')), 'Scan a computer')

    def test_my_assets_hides_scan_a_computer_without_employee(self):
        self.client.force_login(User.objects.create_user(username='scan-none', password='test'))
        self.assertNotContains(self.client.get(reverse('assets:my_assets')), 'Scan a computer')

    def test_my_assets_renders_waiting_confirmation(self):
        ticket = self.awaiting()
        response = self.client.get(reverse('assets:my_assets'))
        self.assertContains(response, 'Ana Owner')
        self.assertContains(response, reverse('assets:my_asset_scan_confirm', args=[ticket.pk]))
        self.assertContains(response, 'Confirm transfer')

    def test_download_exposes_confirm_url(self):
        response = self.client.post(reverse('assets:my_asset_register_scan'), {'ownership_confirmed': '1'})
        ticket = CaptureTicket.objects.get()
        self.assertEqual(response['X-Scan-Confirm-Url'], reverse('assets:my_asset_scan_confirm', args=[ticket.pk]))

    def test_confirm_view_transfers_computer(self):
        ticket = self.awaiting()
        response = self.confirm(ticket, HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'captured')
        self.assertEqual(data['outcome'], 'transferred')
        self.assertEqual(self.active_assignment(ticket.asset).employee, self.employee)

    def test_confirm_view_without_json_redirects(self):
        ticket = self.awaiting()
        response = self.confirm(ticket, follow=True)
        self.assertRedirects(response, reverse('assets:my_assets'))
        self.assertContains(response, 'transferred to you')

    def test_confirm_view_requires_post(self):
        ticket = self.awaiting()
        self.assertEqual(self.client.get(reverse('assets:my_asset_scan_confirm', args=[ticket.pk])).status_code, 405)

    def test_confirm_view_of_other_user_is_404(self):
        ticket = self.awaiting()
        self.client.force_login(self.owner_user)
        self.assertEqual(self.confirm(ticket).status_code, 404)
        self.assertFalse(AssetTransfer.objects.exists())

    def test_confirm_view_expired_returns_error(self):
        ticket = self.awaiting()
        CaptureTicket.objects.filter(pk=ticket.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        response = self.confirm(ticket, HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()['error_code'], 'ticket_expired')

    def test_previous_holder_sees_dispute_action(self):
        traslado = self.transfer()
        self.client.force_login(self.owner_user)
        response = self.client.get(reverse('assets:my_assets'))
        self.assertContains(response, 'Dispute transfer')
        self.assertContains(response, 'Bea Scanner')
        self.assertContains(response, reverse('assets:my_asset_transfer_dispute', args=[traslado.pk]))

    def test_dispute_action_disappears_after_seven_days(self):
        traslado = self.transfer()
        AssetTransfer.objects.filter(pk=traslado.pk).update(transferred_at=timezone.now() - timedelta(days=8))
        self.client.force_login(self.owner_user)
        self.assertNotContains(self.client.get(reverse('assets:my_assets')), 'Dispute transfer')

    def test_dispute_view_marks_transfer(self):
        traslado = self.transfer()
        self.client.force_login(self.owner_user)
        response = self.client.post(
            reverse('assets:my_asset_transfer_dispute', args=[traslado.pk]),
            {'reason': 'I still use it'},
            follow=True,
        )
        self.assertRedirects(response, reverse('assets:my_assets'))
        self.assertContains(response, 'An administrator will review it')
        self.assertContains(response, 'waiting for an administrator')
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'disputed')

    def test_dispute_view_without_reason_shows_error(self):
        traslado = self.transfer()
        self.client.force_login(self.owner_user)
        response = self.client.post(
            reverse('assets:my_asset_transfer_dispute', args=[traslado.pk]),
            {'reason': ''},
            follow=True,
        )
        self.assertContains(response, 'Explain why')
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'completed')

    def test_dispute_view_by_new_holder_is_refused(self):
        traslado = self.transfer()
        response = self.client.post(
            reverse('assets:my_asset_transfer_dispute', args=[traslado.pk]),
            {'reason': 'Mine'},
        )
        self.assertEqual(response.status_code, 404)
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'completed')

    def test_dispute_view_requires_post(self):
        traslado = self.transfer()
        self.client.force_login(self.owner_user)
        url = reverse('assets:my_asset_transfer_dispute', args=[traslado.pk])
        self.assertEqual(self.client.get(url).status_code, 405)


@mock.patch.dict(os.environ, {'BREVO_API_KEY': 'test-key'})
@mock.patch('assets.notifications.send_email_via_brevo', return_value=(True, ''))
class ScanNotificationTests(TransferDisputeFixtures, TestCase):
    def setUp(self):
        super().setUp()
        self.owner.email = 'ana.owner@example.com'
        self.owner.save(update_fields=('email',))
        self.admin_user = User.objects.create_user(username='scan-admin', password='test')
        Employee.objects.create(
            employeeID=9413,
            first_name='Ada',
            last_name='Admin',
            email='ada.admin@example.com',
            is_admin=True,
            Location=self.location,
            user=self.admin_user,
        )
        lector = User.objects.create_user(username='scan-reader', password='test')
        Employee.objects.create(
            employeeID=9414,
            first_name='Rex',
            last_name='Reader',
            email='rex.reader@example.com',
            is_admin=True,
            is_read_only=True,
            Location=self.location,
            user=lector,
        )

    def test_confirmed_transfer_emails_previous_holder(self, send):
        with self.captureOnCommitCallbacks(execute=True):
            traslado = self.transfer()
        send.assert_called_once()
        subject, message, recipients = send.call_args[0]
        self.assertEqual(recipients, ['ana.owner@example.com'])
        self.assertIn('Bea Scanner', subject)
        self.assertIn(traslado.asset.serial_number, message)
        self.assertIn('Dispute transfer', message)

    def test_previous_holder_without_email_gets_nothing(self, send):
        self.owner.email = ''
        self.owner.save(update_fields=('email',))
        with self.captureOnCommitCallbacks(execute=True):
            self.transfer()
        send.assert_not_called()

    def test_waiting_for_confirmation_sends_nothing(self, send):
        self.assign(self.asset(), self.owner)
        with self.captureOnCommitCallbacks(execute=True):
            self.scan(serial_number='SN-OLD-1')
        send.assert_not_called()

    def test_scan_alert_marks_asset_and_emails_managers(self, send):
        self.asset('SN-RET', status='retired', current_warehouse=self.discontinued)
        with self.captureOnCommitCallbacks(execute=True):
            _, asset, _ = self.scan(serial_number='SN-RET')
        asset.refresh_from_db()
        self.assertEqual(asset.scan_alert, 'retired')
        log = AssetAuditLog.objects.get(entity_id=str(asset.pk), action='scan_alert')
        self.assertEqual(log.after['scan_alert'], 'retired')
        send.assert_called_once()
        subject, message, recipients = send.call_args[0]
        self.assertEqual(recipients, ['ada.admin@example.com'])
        self.assertIn('retired', subject)
        self.assertIn(reverse('assets:asset_detail', args=[asset.pk]), message)

    def test_regular_scan_sets_no_alert(self, send):
        with self.captureOnCommitCallbacks(execute=True):
            _, asset, _ = self.scan()
        asset.refresh_from_db()
        self.assertEqual(asset.scan_alert, '')
        send.assert_not_called()

    def test_dispute_emails_managers(self, send):
        with self.captureOnCommitCallbacks(execute=True):
            traslado = self.transfer()
        send.reset_mock()
        with self.captureOnCommitCallbacks(execute=True):
            services.dispute_transfer(self.owner_user, traslado, 'It is on my desk')
        send.assert_called_once()
        subject, message, recipients = send.call_args[0]
        self.assertEqual(recipients, ['ada.admin@example.com'])
        self.assertIn('It is on my desk', message)
        self.assertIn(reverse('assets:transfer_resolve', args=[traslado.pk]), message)

    def test_refused_dispute_sends_nothing(self, send):
        traslado = self.transfer()
        with self.captureOnCommitCallbacks(execute=True):
            with self.assertRaises(services.AssetPermissionDenied):
                services.dispute_transfer(self.user, traslado, 'Not mine')
        send.assert_not_called()

    def test_brevo_failure_does_not_undo_transfer(self, send):
        send.return_value = (False, 'Brevo API error 401')
        with self.captureOnCommitCallbacks(execute=True):
            traslado = self.transfer()
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'completed')
        self.assertEqual(self.active_assignment(traslado.asset).employee, self.employee)

    def resolve(self, decision, note=''):
        traslado = self.transfer()
        traslado = services.dispute_transfer(self.owner_user, traslado, 'Still mine')
        self.employee.email = 'bea.scanner@example.com'
        self.employee.save(update_fields=('email',))
        with self.captureOnCommitCallbacks(execute=True):
            services.resolve_transfer(self.admin_user, traslado, decision, note)
        return traslado

    def test_confirmed_resolution_emails_both_holders(self, send):
        self.resolve('confirm', 'Checked with IT')
        self.assertEqual(send.call_count, 2)
        destinatarios = [llamada[0][2] for llamada in send.call_args_list]
        self.assertEqual(destinatarios, [['ana.owner@example.com'], ['bea.scanner@example.com']])
        subject, message, _ = send.call_args_list[0][0]
        self.assertIn('Transfer confirmed', subject)
        self.assertIn('stays with Bea Scanner', message)
        self.assertIn('Checked with IT', message)

    def test_reverted_resolution_emails_both_holders(self, send):
        self.resolve('revert')
        self.assertEqual(send.call_count, 2)
        subject, message, _ = send.call_args_list[1][0]
        self.assertIn('Transfer reverted', subject)
        self.assertIn('assigned again to Ana Owner', message)

    def test_resolution_skips_holder_without_email(self, send):
        self.owner.email = ''
        self.owner.save(update_fields=('email',))
        self.resolve('confirm')
        send.assert_called_once()
        self.assertEqual(send.call_args[0][2], ['bea.scanner@example.com'])

    def test_refused_resolution_sends_nothing(self, send):
        traslado = self.transfer()
        with self.captureOnCommitCallbacks(execute=True):
            with self.assertRaises(services.AssetValidationError):
                services.resolve_transfer(self.admin_user, traslado, 'confirm')
        send.assert_not_called()

    def test_missing_api_key_skips_sending(self, send):
        with mock.patch.dict(os.environ, {'BREVO_API_KEY': ''}):
            with self.captureOnCommitCallbacks(execute=True):
                self.transfer()
        send.assert_not_called()


class TransferResolutionFixtures(TransferDisputeFixtures):
    def setUp(self):
        super().setUp()
        self.admin_user = User.objects.create_user(username='resolve-admin', password='test')
        Employee.objects.create(
            employeeID=9415,
            first_name='Ada',
            last_name='Admin',
            is_admin=True,
            Location=self.location,
            user=self.admin_user,
        )
        self.manager_user = User.objects.create_user(username='resolve-manager', password='test')
        Employee.objects.create(
            employeeID=9416,
            first_name='Max',
            last_name='Manager',
            is_manager=True,
            Location=self.location,
            user=self.manager_user,
        )

    def disputed(self, serial='SN-OLD-1'):
        traslado = self.transfer(serial)
        return services.dispute_transfer(self.owner_user, traslado, 'Still mine')


class TransferResolutionServiceTests(TransferResolutionFixtures, TestCase):
    def test_confirm_keeps_new_holder(self):
        traslado = self.disputed()
        resuelto = services.resolve_transfer(self.admin_user, traslado, 'confirm', '  Checked with   IT ')
        self.assertEqual(resuelto.status, 'confirmed')
        self.assertEqual(resuelto.resolved_by, self.admin_user)
        self.assertEqual(resuelto.resolution_note, 'Checked with IT')
        self.assertEqual(self.active_assignment(traslado.asset), traslado.to_assignment)
        log = AssetAuditLog.objects.get(entity_type='transfer', entity_id=str(traslado.pk), action='resolve_transfer')
        self.assertEqual(log.before['status'], 'disputed')
        self.assertEqual(log.after['decision'], 'confirm')
        self.assertIsNone(log.after['returned_assignment_id'])

    def test_revert_returns_computer_to_previous_holder(self):
        traslado = self.disputed()
        resuelto = services.resolve_transfer(self.admin_user, traslado, 'revert')
        self.assertEqual(resuelto.status, 'reverted')
        self.assertIsNone(resuelto.resolution_note)
        anterior = AssetAssignment.objects.get(pk=traslado.to_assignment_id)
        self.assertIsNotNone(anterior.returned_at)
        self.assertEqual(anterior.returned_by, self.admin_user)
        actual = self.active_assignment(traslado.asset)
        self.assertEqual(actual.employee, self.owner)
        self.assertEqual(actual.location, self.other_location)
        self.assertEqual(actual.assigned_by, self.admin_user)
        traslado.asset.refresh_from_db()
        self.assertEqual(traslado.asset.status, 'assigned')
        log = AssetAuditLog.objects.get(entity_type='transfer', entity_id=str(traslado.pk), action='resolve_transfer')
        self.assertEqual(log.after['returned_assignment_id'], actual.pk)
        self.assertTrue(
            AssetAuditLog.objects.filter(entity_type='assignment', entity_id=str(actual.pk), action='assign').exists()
        )

    def test_revert_ignores_scan_limit_of_previous_holder(self):
        traslado = self.disputed()
        for numero in range(3):
            self.assign(self.asset(f'SN-LIM-{numero}'), self.owner)
        services.resolve_transfer(self.admin_user, traslado, 'revert')
        self.assertEqual(self.active_assignment(traslado.asset).employee, self.owner)

    def test_non_admins_cannot_resolve(self):
        traslado = self.disputed()
        for user in (self.manager_user, self.owner_user, self.user):
            with self.subTest(user=user.username):
                with self.assertRaises(services.AssetPermissionDenied):
                    services.resolve_transfer(user, traslado, 'revert')
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'disputed')
        self.assertEqual(
            AssetAuditLog.objects.filter(entity_type='transfer', entity_id=str(traslado.pk), action='denied').count(),
            3,
        )

    def test_only_disputed_transfers_can_be_resolved(self):
        traslado = self.transfer()
        with self.assertRaises(services.AssetValidationError):
            services.resolve_transfer(self.admin_user, traslado, 'confirm')
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'completed')
        log = AssetAuditLog.objects.get(entity_type='transfer', entity_id=str(traslado.pk), action='denied')
        self.assertEqual(log.after['code'], 'not_disputed')

    def test_resolving_twice_is_refused(self):
        traslado = self.disputed()
        services.resolve_transfer(self.admin_user, traslado, 'confirm')
        with self.assertRaises(services.AssetValidationError):
            services.resolve_transfer(self.admin_user, traslado, 'revert')
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'confirmed')

    def test_revert_refused_when_computer_changed_hands(self):
        traslado = self.disputed()
        actual = self.active_assignment(traslado.asset)
        actual.returned_at = timezone.now()
        actual.save(update_fields=('returned_at',))
        with self.assertRaises(services.AssetValidationError) as ctx:
            services.resolve_transfer(self.admin_user, traslado, 'revert')
        self.assertIn('changed hands', str(ctx.exception))
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'disputed')
        self.assertFalse(AssetAssignment.objects.filter(asset=traslado.asset, returned_at__isnull=True).exists())
        log = AssetAuditLog.objects.get(entity_type='transfer', entity_id=str(traslado.pk), action='denied')
        self.assertEqual(log.after['code'], 'transfer_changed')

    def test_revert_refused_when_previous_holder_inactive(self):
        traslado = self.disputed()
        self.owner.is_active = False
        self.owner.save(update_fields=('is_active',))
        with self.assertRaises(services.AssetValidationError):
            services.resolve_transfer(self.admin_user, traslado, 'revert')
        self.assertEqual(self.active_assignment(traslado.asset), traslado.to_assignment)

    def test_invalid_decision_and_long_note(self):
        traslado = self.disputed()
        with self.assertRaises(services.AssetValidationError):
            services.resolve_transfer(self.admin_user, traslado, 'maybe')
        with self.assertRaises(services.AssetValidationError):
            services.resolve_transfer(self.admin_user, traslado, 'confirm', 'x' * 501)
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'disputed')



class DisputedTransferScanTests(TransferResolutionFixtures, TestCase):
    def scan_as_owner(self, serial='SN-OLD-1'):
        _, token = self.issue(self.owner_user)
        return services.register_scan_capture(token, self.payload(serial_number=serial))

    def test_scan_transfer_is_refused_while_dispute_is_open(self):
        traslado = self.disputed()
        self.assert_rejected(self.scan_as_owner, 'transfer_disputed', 409)
        self.assertEqual(self.active_assignment(traslado.asset), traslado.to_assignment)
        self.assertEqual(AssetTransfer.objects.count(), 1)
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'disputed')
        ticket = CaptureTicket.objects.filter(user=self.owner_user, purpose='register').latest('pk')
        self.assertEqual(ticket.result, 'rejected')
        self.assertEqual(ticket.result_code, 'transfer_disputed')
        self.assertTrue(
            AssetAuditLog.objects.filter(action='denied', after__code='transfer_disputed').exists()
        )

    def test_confirm_is_refused_if_dispute_opened_while_waiting(self):
        traslado = self.transfer()
        self.scan_as_owner()
        ticket = CaptureTicket.objects.filter(user=self.owner_user, purpose='register').latest('pk')
        self.assertEqual(ticket.result, 'awaiting_confirmation')
        services.dispute_transfer(self.owner_user, traslado, 'Still mine')
        self.assert_rejected(
            lambda: services.confirm_scan_transfer(self.owner_user, ticket), 'transfer_disputed', 409,
        )
        self.assertEqual(self.active_assignment(traslado.asset), traslado.to_assignment)
        self.assertEqual(AssetTransfer.objects.count(), 1)

    def test_holder_can_rescan_own_disputed_computer(self):
        traslado = self.disputed()
        outcome, _, _ = self.scan(serial_number='SN-OLD-1')
        self.assertEqual(outcome, 'updated')
        self.assertEqual(self.active_assignment(traslado.asset), traslado.to_assignment)

    def changed_hands(self):
        traslado = self.disputed()
        actual = self.active_assignment(traslado.asset)
        actual.returned_at = timezone.now()
        actual.save(update_fields=('returned_at',))
        self.assign(traslado.asset, self.owner)
        return traslado

    def test_close_dispute_when_computer_changed_hands(self):
        traslado = self.changed_hands()
        actual = self.active_assignment(traslado.asset)
        cerrado = services.resolve_transfer(self.admin_user, traslado, 'close', 'Recovered by Ana')
        self.assertEqual(cerrado.status, 'closed')
        self.assertEqual(cerrado.resolved_by, self.admin_user)
        self.assertEqual(cerrado.resolution_note, 'Recovered by Ana')
        self.assertEqual(self.active_assignment(traslado.asset), actual)
        log = AssetAuditLog.objects.get(entity_type='transfer', entity_id=str(traslado.pk), action='resolve_transfer')
        self.assertEqual(log.after['decision'], 'close')
        self.assertFalse(selectors.asset_list_for_user(self.admin_user, scan_alerts=True).exists())

    def test_confirm_is_refused_when_computer_changed_hands(self):
        traslado = self.changed_hands()
        with self.assertRaises(services.AssetValidationError) as ctx:
            services.resolve_transfer(self.admin_user, traslado, 'confirm')
        self.assertIn('changed hands', str(ctx.exception))
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'disputed')

    def test_close_is_refused_while_new_holder_keeps_computer(self):
        traslado = self.disputed()
        with self.assertRaises(services.AssetValidationError):
            services.resolve_transfer(self.admin_user, traslado, 'close')
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'disputed')
        log = AssetAuditLog.objects.get(entity_type='transfer', entity_id=str(traslado.pk), action='denied')
        self.assertEqual(log.after['code'], 'transfer_not_changed')

    def test_resolve_screen_offers_only_close_when_changed_hands(self):
        traslado = self.changed_hands()
        self.client.force_login(self.admin_user)
        url = reverse('assets:transfer_resolve', args=[traslado.pk])
        response = self.client.get(url)
        self.assertContains(response, 'value="close"')
        self.assertNotContains(response, 'value="confirm"')
        self.assertNotContains(response, 'value="revert"')
        response = self.client.post(url, {'decision': 'close'})
        self.assertRedirects(response, reverse('assets:asset_detail', args=[traslado.asset_id]))
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'closed')

    def test_resolve_screen_hides_close_while_new_holder_keeps_computer(self):
        traslado = self.disputed()
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:transfer_resolve', args=[traslado.pk]))
        self.assertNotContains(response, 'value="close"')
        self.assertContains(response, 'value="confirm"')

    def taken_back(self):
        traslado = self.transfer()
        self.scan_as_owner()
        ticket = CaptureTicket.objects.filter(user=self.owner_user, purpose='register').latest('pk')
        services.confirm_scan_transfer(self.owner_user, ticket)
        traslado.refresh_from_db()
        return traslado

    def test_previous_holder_cannot_dispute_after_taking_computer_back(self):
        traslado = self.taken_back()
        with self.assertRaises(services.AssetValidationError) as ctx:
            services.dispute_transfer(self.owner_user, traslado, 'Still mine')
        self.assertIn('changed hands', str(ctx.exception))
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'completed')
        log = AssetAuditLog.objects.get(entity_type='transfer', entity_id=str(traslado.pk), action='denied')
        self.assertEqual(log.after['code'], 'transfer_changed')

    def test_my_assets_hides_transfer_after_computer_changed_hands(self):
        traslado = self.taken_back()
        self.assertFalse(traslado.can_be_disputed(timezone.now()))
        self.assertEqual(selectors.transfers_from_employee(self.owner), [])
        self.client.force_login(self.owner_user)
        response = self.client.get(reverse('assets:my_assets'))
        self.assertNotContains(response, 'Transferred from you')
        self.assertNotContains(response, f'disputeModal{traslado.pk}')

    def test_my_assets_keeps_resolved_transfer_after_computer_changed_hands(self):
        traslado = self.changed_hands()
        services.resolve_transfer(self.admin_user, traslado, 'close')
        filas = selectors.transfers_from_employee(self.owner)
        self.assertEqual([fila['transfer'] for fila in filas], [traslado])

    def test_new_previous_holder_can_still_dispute_return(self):
        traslado = self.taken_back()
        filas = selectors.transfers_from_employee(self.employee)
        self.assertEqual(len(filas), 1)
        self.assertNotEqual(filas[0]['transfer'], traslado)
        self.assertTrue(filas[0]['can_dispute'])

class ScanAlertTests(TransferResolutionFixtures, TestCase):
    def alerted(self, serial='SN-RET'):
        self.asset(serial, status='retired', current_warehouse=self.discontinued)
        _, asset, _ = self.scan(serial_number=serial)
        asset.refresh_from_db()
        return asset

    def test_clear_scan_alert(self):
        asset = self.alerted()
        services.clear_scan_alert(self.admin_user, asset)
        asset.refresh_from_db()
        self.assertEqual(asset.scan_alert, '')
        log = AssetAuditLog.objects.get(entity_id=str(asset.pk), action='review_scan_alert')
        self.assertEqual(log.before['scan_alert'], 'retired')

    def test_clear_scan_alert_requires_admin(self):
        asset = self.alerted()
        with self.assertRaises(services.AssetPermissionDenied):
            services.clear_scan_alert(self.manager_user, asset)
        asset.refresh_from_db()
        self.assertEqual(asset.scan_alert, 'retired')

    def test_clear_without_alert_is_refused(self):
        with self.assertRaises(services.AssetValidationError):
            services.clear_scan_alert(self.admin_user, self.asset())

    def test_filter_lists_alerts_and_open_disputes(self):
        alertado = self.alerted()
        disputado = self.disputed('SN-DIS').asset
        resuelto = self.disputed('SN-RES')
        services.resolve_transfer(self.admin_user, resuelto, 'confirm')
        self.asset('SN-PLAIN')
        encontrados = set(selectors.asset_list_for_user(self.admin_user, scan_alerts=True))
        self.assertEqual(encontrados, {alertado, disputado})
        self.assertEqual(selectors.scan_alert_count(self.admin_user), 2)

    def test_list_view_filter_and_badges(self):
        alertado = self.alerted()
        disputado = self.disputed('SN-DIS').asset
        self.asset('SN-PLAIN')
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:asset_list'), {'review': 'scan_alerts'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual({asset.pk for asset in response.context['assets']}, {alertado.pk, disputado.pk})
        self.assertContains(response, 'Scan alert: Retired')
        self.assertContains(response, 'Disputed transfer')
        self.assertContains(response, 'value="scan_alerts" selected')
        self.assertContains(response, '<div class="col-md-auto">\n                <label class="form-label" for="review">', html=False)

    def test_list_view_ignores_filter_for_non_admins(self):
        self.alerted()
        self.client.force_login(self.manager_user)
        response = self.client.get(reverse('assets:asset_list'), {'review': 'scan_alerts'})
        self.assertEqual(response.context['selected_review'], '')
        self.assertNotContains(response, 'Scan alerts')

    def test_dashboard_shows_scan_alert_count(self):
        self.alerted()
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:dashboard'))
        self.assertContains(response, '1 asset with scan alerts')
        self.assertContains(response, '?review=scan_alerts')

    def test_detail_shows_alert_and_dispute(self):
        asset = self.alerted()
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:asset_detail', args=[asset.pk]))
        self.assertContains(response, reverse('assets:asset_scan_alert_review', args=[asset.pk]))
        traslado = self.disputed('SN-DIS')
        response = self.client.get(reverse('assets:asset_detail', args=[traslado.asset_id]))
        self.assertContains(response, reverse('assets:transfer_resolve', args=[traslado.pk]))

    def test_review_view_clears_alert(self):
        asset = self.alerted()
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse('assets:asset_scan_alert_review', args=[asset.pk]))
        self.assertRedirects(response, reverse('assets:asset_detail', args=[asset.pk]))
        asset.refresh_from_db()
        self.assertEqual(asset.scan_alert, '')

    def test_review_view_requires_admin_and_post(self):
        asset = self.alerted()
        self.client.force_login(self.manager_user)
        response = self.client.post(reverse('assets:asset_scan_alert_review', args=[asset.pk]))
        self.assertEqual(response.status_code, 403)
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:asset_scan_alert_review', args=[asset.pk]))
        self.assertEqual(response.status_code, 405)


class TransferResolveScreenTests(TransferResolutionFixtures, TestCase):
    def url(self, traslado):
        return reverse('assets:transfer_resolve', args=[traslado.pk])

    def test_admin_sees_dispute_details(self):
        traslado = self.disputed()
        self.client.force_login(self.admin_user)
        response = self.client.get(self.url(traslado))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ana Owner')
        self.assertContains(response, 'Bea Scanner')
        self.assertContains(response, 'Still mine')
        self.assertContains(response, 'value="revert"')

    def test_non_admins_get_403(self):
        traslado = self.disputed()
        for user in (self.manager_user, self.owner_user):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(self.url(traslado)).status_code, 403)
                self.assertEqual(self.client.post(self.url(traslado), {'decision': 'revert'}).status_code, 403)
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'disputed')

    def test_unknown_transfer_is_404(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:transfer_resolve', args=[999999]))
        self.assertEqual(response.status_code, 404)

    def test_post_revert(self):
        traslado = self.disputed()
        self.client.force_login(self.admin_user)
        response = self.client.post(self.url(traslado), {'decision': 'revert', 'note': 'Wrong person'})
        self.assertRedirects(response, reverse('assets:asset_detail', args=[traslado.asset_id]))
        traslado.refresh_from_db()
        self.assertEqual(traslado.status, 'reverted')
        self.assertEqual(traslado.resolution_note, 'Wrong person')
        self.assertEqual(self.active_assignment(traslado.asset).employee, self.owner)

    def test_resolved_transfer_shows_no_buttons(self):
        traslado = self.disputed()
        services.resolve_transfer(self.admin_user, traslado, 'confirm')
        self.client.force_login(self.admin_user)
        response = self.client.get(self.url(traslado))
        self.assertContains(response, 'Confirmed')
        self.assertNotContains(response, 'value="revert"')

    def test_post_error_shows_message(self):
        traslado = self.disputed()
        self.client.force_login(self.admin_user)
        response = self.client.post(self.url(traslado), {'decision': 'confirm', 'note': 'x' * 501})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '500 characters or fewer')
