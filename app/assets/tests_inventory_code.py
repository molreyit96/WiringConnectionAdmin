from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from assets import selectors, services
from assets.models import (
    Asset,
    AssetAssignment,
    AssetAuditLog,
    AssetCategory,
    AssetVersion,
    InventoryCodeSettings,
    Warehouse,
)
from assets.tests import reset_seeded_catalogs
from workOrder.models import Employee, Locations


class InventoryCodeBase(TestCase):
    def setUp(self):
        reset_seeded_catalogs()
        self.location = Locations.objects.create(LocationID=9501, name='Code Office')
        self.other_location = Locations.objects.create(LocationID=9502, name='Code Branch')
        self.closed_location = Locations.objects.create(LocationID=9503, name='Code Closed', is_active=False)
        self.superadmin = self._user(9501, 'code-super', is_superAdmin=True)
        self.admin = self._user(9502, 'code-admin', is_admin=True)
        self.manager = self._user(9503, 'code-manager', is_manager=True)
        self.other_manager = self._user(9504, 'code-manager-b', is_manager=True, Location=self.other_location)
        self.read_only_admin = self._user(9505, 'code-readonly', is_admin=True, is_read_only=True)
        self.holder = self._user(9506, 'code-holder')
        self.homeless = self._user(9507, 'code-homeless', Location=None)
        categoria = AssetCategory.objects.create(code='code-computer', name='Code Computer', kind='computer')
        self.warehouse = Warehouse.objects.create(
            code='code-central',
            name='Code Central',
            warehouse_type='central',
            is_central=True,
        )
        self.asset = Asset.objects.create(
            category=categoria,
            name='Scanned laptop',
            serial_number='SN-CODE-1',
            current_warehouse=self.warehouse,
            status='assigned',
            needs_review=True,
        )
        self.assignment = AssetAssignment.objects.create(
            asset=self.asset,
            employee=self.holder.employee,
            location=self.location,
            assigned_at=timezone.now(),
        )
        self.category = categoria

    def _user(self, numero, username, Location='default', **flags):
        user = User.objects.create_user(username=username, password='test')
        user.employee = Employee.objects.create(
            employeeID=numero,
            first_name=username,
            last_name='Test',
            Location=self.location if Location == 'default' else Location,
            user=user,
            **flags,
        )
        return user

    def _enable(self, prefix='WC-', length=5, next_number=1):
        configuracion = InventoryCodeSettings.load()
        configuracion.enabled = True
        configuracion.prefix = prefix
        configuracion.number_length = length
        configuracion.next_number = next_number
        configuracion.save()
        return configuracion

    def _pending_asset(self, serial, employee, location):
        asset = Asset.objects.create(
            category=self.category,
            name='Scanned desktop',
            serial_number=serial,
            current_warehouse=self.warehouse,
            status='assigned',
            needs_review=True,
        )
        assignment = AssetAssignment.objects.create(
            asset=asset,
            employee=employee,
            location=location,
            assigned_at=timezone.now(),
        )
        return asset, assignment


class InventoryCodeSettingsServiceTests(InventoryCodeBase):
    def test_superadmin_updates_settings_with_audit(self):
        services.update_inventory_code_settings(
            self.superadmin,
            {'enabled': True, 'prefix': ' WC- ', 'number_length': 4, 'next_number': 20},
        )
        configuracion = InventoryCodeSettings.load()
        self.assertTrue(configuracion.enabled)
        self.assertEqual(configuracion.format_code(configuracion.next_number), 'WC-0020')
        self.assertEqual(configuracion.updated_by, self.superadmin)
        log = AssetAuditLog.objects.get(entity_type='inventory_code_settings', action='update')
        self.assertFalse(log.before['enabled'])
        self.assertEqual(log.after['next_number'], 20)

    def test_admin_without_superadmin_is_denied_and_audited(self):
        with self.assertRaises(services.AssetPermissionDenied):
            services.update_inventory_code_settings(
                self.admin,
                {'enabled': True, 'prefix': '', 'number_length': 5, 'next_number': 1},
            )
        self.assertFalse(InventoryCodeSettings.load().enabled)
        self.assertTrue(
            AssetAuditLog.objects.filter(entity_type='inventory_code_settings', action='denied').exists()
        )

    def test_invalid_values_are_rejected(self):
        for datos in (
            {'number_length': 0, 'next_number': 1},
            {'number_length': 13, 'next_number': 1},
            {'number_length': 5, 'next_number': 0},
            {'number_length': 'x', 'next_number': 1},
        ):
            with self.subTest(datos=datos):
                with self.assertRaises(services.AssetValidationError):
                    services.update_inventory_code_settings(self.superadmin, {'prefix': '', **datos})
        self.assertFalse(AssetAuditLog.objects.filter(entity_type='inventory_code_settings').exists())


class AssignInventoryCodeServiceTests(InventoryCodeBase):
    def test_generated_code_clears_review_and_advances_counter(self):
        self._enable()
        services.assign_inventory_code(self.admin, self.asset, 'IGNORED')
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.inventory_number, 'WC-00001')
        self.assertFalse(self.asset.needs_review)
        self.assertEqual(InventoryCodeSettings.load().next_number, 2)
        version = AssetVersion.objects.get(asset=self.asset)
        self.assertEqual(version.changed_fields['inventory_number']['after'], 'WC-00001')
        log = AssetAuditLog.objects.get(entity_id=str(self.asset.pk), action='assign_inventory_code')
        self.assertEqual(log.before['inventory_number'], '')
        self.assertIn('generated', log.reason)

    def test_generated_code_skips_numbers_in_use(self):
        self._enable(next_number=7)
        Asset.objects.create(
            category=self.category,
            name='Old laptop',
            inventory_number='WC-00007',
            current_warehouse=self.warehouse,
        )
        services.assign_inventory_code(self.admin, self.asset)
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.inventory_number, 'WC-00008')
        self.assertEqual(InventoryCodeSettings.load().next_number, 9)

    def test_manual_code_is_required_and_unique(self):
        Asset.objects.create(
            category=self.category,
            name='Old laptop',
            inventory_number='INV-1',
            current_warehouse=self.warehouse,
        )
        with self.assertRaisesMessage(services.AssetValidationError, 'Enter the inventory number.'):
            services.assign_inventory_code(self.admin, self.asset, '  ')
        with self.assertRaisesMessage(services.AssetValidationError, 'already uses'):
            services.assign_inventory_code(self.admin, self.asset, 'INV-1')
        services.assign_inventory_code(self.admin, self.asset, ' INV-2 ')
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.inventory_number, 'INV-2')
        self.assertFalse(self.asset.needs_review)
        self.assertEqual(InventoryCodeSettings.load().next_number, 1)

    def test_asset_with_code_is_rejected(self):
        self.asset.inventory_number = 'INV-9'
        self.asset.save()
        with self.assertRaisesMessage(services.AssetValidationError, 'already has an inventory number'):
            services.assign_inventory_code(self.admin, self.asset, 'INV-10')

    def test_manager_assigns_code_in_own_location(self):
        services.assign_inventory_code(self.manager, self.asset, 'MGR-1')
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.inventory_number, 'MGR-1')

    def test_manager_of_other_location_is_denied_and_audited(self):
        with self.assertRaisesMessage(services.AssetPermissionDenied, 'your location'):
            services.assign_inventory_code(self.other_manager, self.asset, 'MGR-2')
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.inventory_number, '')
        self.assertTrue(self.asset.needs_review)
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_id=str(self.asset.pk), action='denied', user=self.other_manager
            ).exists()
        )

    def test_manager_cannot_code_asset_with_pending_location(self):
        asset, _ = self._pending_asset('SN-CODE-2', self.homeless.employee, None)
        with self.assertRaises(services.AssetPermissionDenied):
            services.assign_inventory_code(self.manager, asset, 'MGR-3')

    def test_regular_and_read_only_users_are_denied(self):
        for usuario in (self.holder, self.read_only_admin):
            with self.subTest(usuario=usuario.username):
                with self.assertRaisesMessage(services.AssetPermissionDenied, 'permission'):
                    services.assign_inventory_code(usuario, self.asset, 'X-1')


class PendingLocationServiceTests(InventoryCodeBase):
    def setUp(self):
        super().setUp()
        self.pending_asset, self.pending = self._pending_asset('SN-LOC-1', self.homeless.employee, None)

    def test_admin_sets_pending_location_with_audit(self):
        services.set_assignment_location(self.admin, self.pending, self.other_location)
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.location, self.other_location)
        log = AssetAuditLog.objects.get(entity_type='assignment', entity_id=str(self.pending.pk), action='update')
        self.assertIsNone(log.before['location_id'])
        self.assertEqual(log.after['location_id'], self.other_location.pk)

    def test_manager_is_denied_and_audited(self):
        with self.assertRaises(services.AssetPermissionDenied):
            services.set_assignment_location(self.manager, self.pending, self.location)
        self.pending.refresh_from_db()
        self.assertIsNone(self.pending.location)
        self.assertTrue(
            AssetAuditLog.objects.filter(entity_type='assignment', action='denied', user=self.manager).exists()
        )

    def test_rejects_inactive_location_existing_location_and_returned_assignment(self):
        with self.assertRaisesMessage(services.AssetValidationError, 'active location'):
            services.set_assignment_location(self.admin, self.pending, self.closed_location)
        with self.assertRaisesMessage(services.AssetValidationError, 'already has a location'):
            services.set_assignment_location(self.admin, self.assignment, self.other_location)
        self.pending.returned_at = timezone.now()
        self.pending.save()
        with self.assertRaisesMessage(services.AssetValidationError, 'no longer active'):
            services.set_assignment_location(self.admin, self.pending, self.location)

    def test_pending_location_selectors(self):
        self.assertEqual(selectors.pending_location_count(self.admin), 1)
        self.assertEqual(selectors.pending_location_count(self.manager), 0)
        listado = selectors.asset_list_for_user(self.admin, pending_location=True)
        self.assertEqual(list(listado), [self.pending_asset])
        self.assertFalse(selectors.asset_list_for_user(self.manager).filter(pk=self.pending_asset.pk).exists())
        services.set_assignment_location(self.admin, self.pending, self.location)
        self.assertEqual(selectors.pending_location_count(self.admin), 0)
        self.assertTrue(selectors.asset_list_for_user(self.manager).filter(pk=self.pending_asset.pk).exists())


class InventoryCodeScreenTests(InventoryCodeBase):
    def test_settings_screen_only_for_superadmin(self):
        url = reverse('assets:inventory_code_settings')
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.superadmin)
        respuesta = self.client.get(url)
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'Entered by hand')
        respuesta = self.client.post(
            url,
            {'enabled': 'on', 'prefix': 'WC-', 'number_length': 5, 'next_number': 3},
            follow=True,
        )
        self.assertContains(respuesta, 'WC-00003')
        self.assertTrue(InventoryCodeSettings.load().enabled)

    def test_settings_link_only_for_superadmin(self):
        url = reverse('assets:inventory_code_settings')
        self.client.force_login(self.admin)
        self.assertNotContains(self.client.get(reverse('assets:dashboard')), url)
        self.client.force_login(self.superadmin)
        self.assertContains(self.client.get(reverse('assets:dashboard')), url)

    def test_detail_offers_generate_button_and_assigns(self):
        self._enable()
        self.client.force_login(self.manager)
        detalle = reverse('assets:asset_detail', args=[self.asset.pk])
        self.assertContains(self.client.get(detalle), 'Generate inventory number')
        respuesta = self.client.post(reverse('assets:asset_inventory_code', args=[self.asset.pk]), follow=True)
        self.assertContains(respuesta, 'Inventory number WC-00001 assigned.')
        self.assertNotContains(respuesta, 'Generate inventory number')

    def test_detail_offers_manual_field_when_generation_is_off(self):
        self.client.force_login(self.admin)
        respuesta = self.client.get(reverse('assets:asset_detail', args=[self.asset.pk]))
        self.assertContains(respuesta, 'name="inventory_number"')
        respuesta = self.client.post(
            reverse('assets:asset_inventory_code', args=[self.asset.pk]),
            {'inventory_number': ''},
            follow=True,
        )
        self.assertContains(respuesta, 'Enter the inventory number.')

    def test_other_manager_and_holder_cannot_assign_code(self):
        url = reverse('assets:asset_inventory_code', args=[self.asset.pk])
        self.client.force_login(self.other_manager)
        self.assertEqual(self.client.post(url, {'inventory_number': 'X'}).status_code, 403)
        self.client.force_login(self.holder)
        self.assertNotContains(
            self.client.get(reverse('assets:asset_detail', args=[self.asset.pk])),
            'name="inventory_number"',
        )
        self.assertEqual(self.client.post(url, {'inventory_number': 'X'}).status_code, 403)
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.inventory_number, '')

    def test_admin_sets_pending_location_from_detail(self):
        asset, pendiente = self._pending_asset('SN-LOC-2', self.homeless.employee, None)
        self.client.force_login(self.admin)
        detalle = self.client.get(reverse('assets:asset_detail', args=[asset.pk]))
        self.assertContains(detalle, 'Pending location')
        self.assertContains(detalle, reverse('assets:assignment_location', args=[pendiente.pk]))
        listado = self.client.get(reverse('assets:asset_list'), {'review': 'pending_location'})
        self.assertContains(listado, 'SN-LOC-2')
        self.assertNotContains(listado, 'SN-CODE-1')
        self.assertContains(self.client.get(reverse('assets:dashboard')), 'without a location')
        respuesta = self.client.post(
            reverse('assets:assignment_location', args=[pendiente.pk]),
            {'location': self.other_location.pk},
            follow=True,
        )
        self.assertContains(respuesta, 'Location set to Code Branch.')
        pendiente.refresh_from_db()
        self.assertEqual(pendiente.location, self.other_location)

    def test_manager_cannot_set_location(self):
        _, pendiente = self._pending_asset('SN-LOC-3', self.homeless.employee, None)
        self.client.force_login(self.manager)
        respuesta = self.client.post(
            reverse('assets:assignment_location', args=[pendiente.pk]),
            {'location': self.location.pk},
        )
        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(
            self.client.get(reverse('assets:asset_list'), {'review': 'pending_location'}).context['selected_review'],
            '',
        )
