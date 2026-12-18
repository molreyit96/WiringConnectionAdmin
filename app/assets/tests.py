import json
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from assets import permissions, selectors, services
from assets.models import (
    Asset,
    AssetAssignment,
    AssetAuditLog,
    AssetCategory,
    AssetVersion,
    CaptureDevice,
    ComputerAssetDetail,
    ConsumableLot,
    ConsumableMaterial,
    ConsumableMovement,
    Provider,
    UniformDetail,
    VehicleDetail,
    Warehouse,
    WarehouseMovement,
)
from workOrder.models import Employee, Locations, employeeLocation, workOrder


def reset_seeded_catalogs():
    Warehouse.objects.filter(code__in=('CENTRAL', 'DISCONTINUED')).delete()
    AssetCategory.objects.filter(
        code__in=('COMPUTER', 'TABLET', 'PERIPHERAL', 'FURNITURE', 'UNIFORM', 'VEHICLE', 'OTHER'),
    ).delete()


class AssetModelConstraintTests(TestCase):
    def setUp(self):
        reset_seeded_catalogs()
        self.location = Locations.objects.create(LocationID=9001, name='Main')
        self.employee = Employee.objects.create(
            employeeID=9001,
            first_name='Asset',
            last_name='Tester',
            Location=self.location,
        )
        self.category = AssetCategory.objects.create(
            code='computer',
            name='Computer',
            kind='computer',
        )
        self.uniform_category = AssetCategory.objects.create(
            code='uniform',
            name='Uniform',
            kind='uniform',
            requires_inventory_number=False,
        )
        self.warehouse = Warehouse.objects.create(
            code='central',
            name='Central',
            warehouse_type='central',
            is_central=True,
        )

    def create_asset(self, **overrides):
        values = {
            'category': self.category,
            'name': 'Laptop',
            'current_warehouse': self.warehouse,
        }
        values.update(overrides)
        return Asset.objects.create(**values)

    def test_employee_cost_flag_defaults_false(self):
        self.assertFalse(self.employee.is_asset_cost_manager)

    def test_only_one_active_central_warehouse(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Warehouse.objects.create(
                    code='central-2',
                    name='Central 2',
                    warehouse_type='central',
                    is_central=True,
                )

    def test_serial_number_is_unique_when_present(self):
        self.create_asset(serial_number='SN-001')
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_asset(serial_number='SN-001')

    def test_empty_serial_number_can_repeat(self):
        self.create_asset(serial_number='')
        self.create_asset(serial_number='')

    def test_one_active_assignment_per_asset(self):
        asset = self.create_asset(status='assigned')
        AssetAssignment.objects.create(
            asset=asset,
            employee=self.employee,
            location=self.location,
            assigned_at=timezone.now(),
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                AssetAssignment.objects.create(
                    asset=asset,
                    employee=self.employee,
                    location=self.location,
                    assigned_at=timezone.now(),
                )

    def test_uniform_code_is_unique(self):
        asset = self.create_asset(
            category=self.uniform_category,
            name='Uniform',
        )
        UniformDetail.objects.create(
            asset=asset,
            uniform_code='UF-001',
            garment_type='Shirt',
            size='M',
            lot_code='LOT-1',
        )
        other_asset = self.create_asset(
            category=self.uniform_category,
            name='Uniform 2',
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UniformDetail.objects.create(
                    asset=other_asset,
                    uniform_code='UF-001',
                    garment_type='Shirt',
                    size='L',
                    lot_code='LOT-2',
                )

    def test_consumable_lot_is_unique_per_provider(self):
        material = ConsumableMaterial.objects.create(
            code='cable',
            name='Cable',
            unit_of_measure='m',
        )
        provider_a = Provider.objects.create(code='P-A', name='Provider A')
        provider_b = Provider.objects.create(code='P-B', name='Provider B')
        ConsumableLot.objects.create(
            material=material,
            lot_code='LOT-1',
            warehouse=self.warehouse,
            provider=provider_a,
            quantity_received=10,
            quantity_on_hand=10,
            received_date=date.today(),
        )
        ConsumableLot.objects.create(
            material=material,
            lot_code='LOT-1',
            warehouse=self.warehouse,
            provider=provider_b,
            quantity_received=5,
            quantity_on_hand=5,
            received_date=date.today(),
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ConsumableLot.objects.create(
                    material=material,
                    lot_code='LOT-1',
                    warehouse=self.warehouse,
                    provider=provider_a,
                    quantity_received=1,
                    quantity_on_hand=1,
                    received_date=date.today(),
                )

    def test_consumable_movement_quantity_must_be_positive(self):
        material = ConsumableMaterial.objects.create(
            code='screws',
            name='Screws',
            unit_of_measure='unit',
        )
        provider = Provider.objects.create(code='P-C', name='Provider C')
        lot = ConsumableLot.objects.create(
            material=material,
            lot_code='LOT-2',
            warehouse=self.warehouse,
            provider=provider,
            quantity_received=10,
            quantity_on_hand=10,
            received_date=date.today(),
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ConsumableMovement.objects.create(
                    material=material,
                    lot=lot,
                    movement_type='consumption',
                    quantity=0,
                    movement_date=date.today(),
                )

    def test_capture_device_token_hash_is_unique(self):
        user = User.objects.create_user(username='agent-user', password='test')
        CaptureDevice.objects.create(
            user=user,
            device_name='PC-1',
            device_identifier='device-1',
            token_hash='hash-1',
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                CaptureDevice.objects.create(
                    user=user,
                    device_name='PC-2',
                    device_identifier='device-2',
                    token_hash='hash-1',
                )


class AssetServiceTests(TestCase):
    def setUp(self):
        reset_seeded_catalogs()
        self.location = Locations.objects.create(LocationID=9101, name='Main')
        self.other_location = Locations.objects.create(LocationID=9102, name='Other')
        self.warehouse = Warehouse.objects.create(
            code='central-service',
            name='Central Service',
            warehouse_type='central',
            is_central=True,
        )
        self.secondary_warehouse = Warehouse.objects.create(
            code='secondary-service',
            name='Secondary Service',
            warehouse_type='secondary',
        )
        self.discontinued_warehouse = Warehouse.objects.create(
            code='discontinued-service',
            name='Discontinued Service',
            warehouse_type='discontinued',
        )
        self.category = AssetCategory.objects.create(
            code='computer-service',
            name='Computer Service',
            kind='computer',
        )
        self.admin_user = User.objects.create_user(username='asset-admin', password='test')
        self.admin = Employee.objects.create(
            employeeID=9101,
            first_name='Asset',
            last_name='Admin',
            Location=self.location,
            user=self.admin_user,
            is_admin=True,
        )
        self.manager_user = User.objects.create_user(username='asset-manager', password='test')
        self.manager = Employee.objects.create(
            employeeID=9102,
            first_name='Asset',
            last_name='Manager',
            Location=self.location,
            user=self.manager_user,
            is_manager=True,
        )
        self.cost_admin_user = User.objects.create_user(username='asset-cost-admin', password='test')
        self.cost_admin = Employee.objects.create(
            employeeID=9103,
            first_name='Asset',
            last_name='Cost',
            Location=self.location,
            user=self.cost_admin_user,
            is_admin=True,
            is_asset_cost_manager=True,
        )
        self.employee = Employee.objects.create(
            employeeID=9104,
            first_name='Asset',
            last_name='Employee',
            Location=self.location,
            is_active=True,
        )
        self.cost_target_user = User.objects.create_user(username='asset-cost-target', password='test')
        self.cost_target = Employee.objects.create(
            employeeID=9106,
            first_name='Asset',
            last_name='Cost Target',
            Location=self.location,
            user=self.cost_target_user,
            is_admin=True,
        )
        self.other_employee = Employee.objects.create(
            employeeID=9105,
            first_name='Other',
            last_name='Employee',
            Location=self.location,
            is_active=True,
        )

    def asset_data(self, **overrides):
        data = {
            'category': self.category,
            'name': 'Service Laptop',
            'serial_number': 'SERVICE-SN-1',
            'inventory_number': 'SERVICE-INV-1',
            'current_warehouse': self.warehouse,
        }
        data.update(overrides)
        return data

    def test_create_asset_creates_movement_version_and_audit(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        self.assertEqual(asset.status, 'available')
        self.assertTrue(asset.versions.filter(version_number=1).exists())
        self.assertTrue(asset.warehouse_movements.filter(movement_type='entry').exists())
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='asset',
                entity_id=str(asset.pk),
                action='create',
            ).exists()
        )

    def test_create_asset_denies_cost_for_admin_without_cost_permission(self):
        with self.assertRaises(services.AssetPermissionDenied):
            services.create_asset(
                self.admin_user,
                self.asset_data(acquisition_cost=Decimal('100.00')),
            )
        self.assertFalse(Asset.objects.exists())
        self.assertTrue(
            AssetAuditLog.objects.filter(entity_type='cost', action='denied').exists()
        )

    def test_update_asset_denies_cost_without_cost_permission(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        with self.assertRaises(services.AssetPermissionDenied):
            services.update_asset(
                self.admin_user,
                asset,
                {'replacement_cost': Decimal('200.00')},
            )
        self.assertTrue(
            AssetAuditLog.objects.filter(entity_type='cost', action='denied').exists()
        )

    def test_cost_admin_can_update_cost(self):
        asset = services.create_asset(self.cost_admin_user, self.asset_data())
        services.update_asset(
            self.cost_admin_user,
            asset,
            {'replacement_cost': Decimal('250.00')},
        )
        asset.refresh_from_db()
        self.assertEqual(asset.replacement_cost, Decimal('250.00'))
        self.assertTrue(
            AssetAuditLog.objects.filter(entity_type='cost', action='cost_change').exists()
        )

    def test_assign_asset_creates_assignment_and_exit_movement(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        assignment = services.assign_asset(
            self.admin_user,
            asset,
            self.employee,
            location=self.location,
        )
        asset.refresh_from_db()
        self.assertEqual(asset.status, 'assigned')
        self.assertIsNone(assignment.returned_at)
        self.assertTrue(
            WarehouseMovement.objects.filter(asset=asset, movement_type='exit').exists()
        )
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='assignment',
                entity_id=str(assignment.pk),
                action='assign',
            ).exists()
        )

    def test_manager_can_assign_within_location(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        assignment = services.assign_asset(
            self.manager_user,
            asset,
            self.employee,
            location=self.location,
        )
        self.assertEqual(assignment.location, self.location)

    def test_manager_cannot_assign_outside_location(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        with self.assertRaises(services.AssetPermissionDenied):
            services.assign_asset(
                self.manager_user,
                asset,
                self.employee,
                location=self.other_location,
            )
        self.assertTrue(
            AssetAuditLog.objects.filter(entity_type='assignment', action='denied').exists()
        )

    def test_return_assignment_closes_and_returns_asset(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        assignment = services.assign_asset(
            self.admin_user,
            asset,
            self.employee,
            location=self.location,
        )
        services.return_assignment(
            self.admin_user,
            assignment,
            'Returned in good condition',
            destination_warehouse=self.warehouse,
        )
        assignment.refresh_from_db()
        asset.refresh_from_db()
        self.assertIsNotNone(assignment.returned_at)
        self.assertEqual(assignment.final_status, 'available')
        self.assertEqual(asset.status, 'available')
        self.assertTrue(
            WarehouseMovement.objects.filter(asset=asset, movement_type='return').exists()
        )

    def test_reassign_asset_closes_old_and_creates_new(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        assignment = services.assign_asset(
            self.admin_user,
            asset,
            self.employee,
            location=self.location,
        )
        new_assignment = services.reassign_asset(
            self.admin_user,
            asset,
            self.other_employee,
            self.location,
            'Moved to another employee',
        )
        assignment.refresh_from_db()
        new_assignment.refresh_from_db()
        self.assertIsNotNone(assignment.returned_at)
        self.assertEqual(assignment.final_status, 'assigned')
        self.assertIsNone(new_assignment.returned_at)
        self.assertEqual(new_assignment.employee, self.other_employee)

    def test_set_cost_manager_updates_flag_and_audits(self):
        services.set_cost_manager(self.cost_admin_user, self.cost_target, True)
        self.cost_target.refresh_from_db()
        self.assertTrue(self.cost_target.is_asset_cost_manager)
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='cost',
                entity_id=str(self.cost_target.pk),
                action='cost_change',
            ).exists()
        )

    def test_set_cost_manager_rejects_non_admin(self):
        with self.assertRaises(services.AssetValidationError):
            services.set_cost_manager(self.cost_admin_user, self.employee, True)

    def test_set_cost_manager_rejects_self_grant(self):
        with self.assertRaises(services.AssetPermissionDenied):
            services.set_cost_manager(self.admin_user, self.admin, True)
        self.admin.refresh_from_db()
        self.assertFalse(self.admin.is_asset_cost_manager)
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='cost',
                entity_id=str(self.admin.pk),
                action='denied',
            ).exists()
        )

    def test_set_cost_manager_rejects_self_change_by_cost_admin(self):
        with self.assertRaises(services.AssetPermissionDenied):
            services.set_cost_manager(self.cost_admin_user, self.cost_admin, False)
        self.cost_admin.refresh_from_db()
        self.assertTrue(self.cost_admin.is_asset_cost_manager)

    def test_set_cost_manager_requires_cost_permission(self):
        with self.assertRaises(services.AssetPermissionDenied):
            services.set_cost_manager(self.admin_user, self.cost_target, True)
        self.cost_target.refresh_from_db()
        self.assertFalse(self.cost_target.is_asset_cost_manager)
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='cost',
                entity_id=str(self.cost_target.pk),
                action='denied',
            ).exists()
        )

    def test_superadmin_can_set_cost_manager_without_cost_flag(self):
        super_user = User.objects.create_user(username='asset-super', password='test')
        Employee.objects.create(
            employeeID=9107,
            first_name='Asset',
            last_name='Super',
            Location=self.location,
            user=super_user,
            is_superAdmin=True,
        )
        services.set_cost_manager(super_user, self.cost_target, True)
        self.cost_target.refresh_from_db()
        self.assertTrue(self.cost_target.is_asset_cost_manager)

    def test_manager_with_cost_flag_cannot_view_cost(self):
        self.manager.is_asset_cost_manager = True
        self.manager.save(update_fields=('is_asset_cost_manager',))
        self.assertFalse(permissions.can_view_cost(self.manager_user))

    def test_create_asset_requires_central_warehouse(self):
        with self.assertRaises(services.AssetValidationError):
            services.create_asset(
                self.admin_user,
                self.asset_data(current_warehouse=self.secondary_warehouse),
            )
        self.assertFalse(Asset.objects.exists())

    def test_move_to_discontinued_requires_discontinued_type(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        with self.assertRaises(services.AssetValidationError):
            services.discontinue_asset(
                self.admin_user,
                asset,
                self.secondary_warehouse,
                'No longer used',
            )
        asset.refresh_from_db()
        self.assertEqual(asset.status, 'available')

    def test_discontinue_asset_moves_to_discontinued_warehouse(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        services.discontinue_asset(
            self.admin_user,
            asset,
            self.discontinued_warehouse,
            'No longer used',
        )
        asset.refresh_from_db()
        self.assertEqual(asset.status, 'discontinued')
        self.assertEqual(asset.current_warehouse, self.discontinued_warehouse)
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='warehouse',
                entity_id=str(asset.pk),
                action='discontinue',
            ).exists()
        )

    def test_manager_cannot_assign_from_secondary_warehouse(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        services.move_asset(
            self.admin_user,
            asset,
            self.secondary_warehouse,
            'Move to secondary',
        )
        asset.refresh_from_db()
        with self.assertRaises(services.AssetPermissionDenied):
            services.assign_asset(
                self.manager_user,
                asset,
                self.employee,
                location=self.location,
            )

    def test_manager_cannot_discontinue_on_return(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        assignment = services.assign_asset(
            self.manager_user,
            asset,
            self.employee,
            location=self.location,
        )
        with self.assertRaises(services.AssetPermissionDenied):
            services.return_assignment(
                self.manager_user,
                assignment,
                'No longer used',
                final_status='discontinued',
                destination_warehouse=self.discontinued_warehouse,
            )

    def test_return_discontinued_requires_discontinued_warehouse(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        assignment = services.assign_asset(
            self.admin_user,
            asset,
            self.employee,
            location=self.location,
        )
        with self.assertRaises(services.AssetValidationError):
            services.return_assignment(
                self.admin_user,
                assignment,
                'No longer used',
                final_status='discontinued',
                destination_warehouse=self.secondary_warehouse,
            )

    def test_move_assigned_asset_is_blocked(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        services.assign_asset(
            self.admin_user,
            asset,
            self.employee,
            location=self.location,
        )
        with self.assertRaises(services.AssetValidationError):
            services.move_asset(
                self.admin_user,
                asset,
                self.secondary_warehouse,
                'Move while assigned',
            )

    def test_update_assigned_asset_warehouse_is_blocked(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        services.assign_asset(
            self.admin_user,
            asset,
            self.employee,
            location=self.location,
        )
        with self.assertRaises(services.AssetValidationError):
            services.update_asset(
                self.admin_user,
                asset,
                {'current_warehouse': self.secondary_warehouse},
            )

    def test_assignment_rejects_location_not_available_to_employee(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        with self.assertRaises(services.AssetValidationError):
            services.assign_asset(
                self.admin_user,
                asset,
                self.employee,
                location=self.other_location,
            )

    def test_assignment_allows_employee_additional_location(self):
        employeeLocation.objects.create(
            employeeID=self.employee,
            LocationID=self.other_location,
        )
        asset = services.create_asset(self.admin_user, self.asset_data())
        assignment = services.assign_asset(
            self.admin_user,
            asset,
            self.employee,
            location=self.other_location,
        )
        self.assertEqual(assignment.location, self.other_location)

    def test_return_before_assignment_is_rejected(self):
        asset = services.create_asset(self.admin_user, self.asset_data())
        assignment = services.assign_asset(
            self.admin_user,
            asset,
            self.employee,
            location=self.location,
            assigned_at=timezone.now(),
        )
        with self.assertRaises(services.AssetValidationError):
            services.return_assignment(
                self.admin_user,
                assignment,
                'Invalid date',
                returned_at=assignment.assigned_at - timedelta(days=1),
            )


class AssetViewTests(TestCase):
    def setUp(self):
        reset_seeded_catalogs()
        self.location = Locations.objects.create(LocationID=9201, name='View Main')
        self.other_location = Locations.objects.create(LocationID=9204, name='View Other')
        self.warehouse = Warehouse.objects.create(
            code='central-view',
            name='Central View',
            warehouse_type='central',
            is_central=True,
        )
        self.secondary_warehouse = Warehouse.objects.create(
            code='secondary-view',
            name='Secondary View',
            warehouse_type='secondary',
        )
        self.category = AssetCategory.objects.create(
            code='computer-view',
            name='Computer View',
            kind='computer',
        )
        self.admin_user = User.objects.create_user(username='view-admin', password='test')
        self.admin = Employee.objects.create(
            employeeID=9201,
            first_name='View',
            last_name='Admin',
            Location=self.location,
            user=self.admin_user,
            is_admin=True,
        )
        self.manager_user = User.objects.create_user(username='view-manager', password='test')
        self.manager = Employee.objects.create(
            employeeID=9202,
            first_name='View',
            last_name='Manager',
            Location=self.location,
            user=self.manager_user,
            is_manager=True,
        )
        self.plain_user = User.objects.create_user(username='view-user', password='test')
        self.plain_employee = Employee.objects.create(
            employeeID=9203,
            first_name='View',
            last_name='User',
            Location=self.location,
            user=self.plain_user,
            is_active=True,
        )

    def create_asset(self):
        return services.create_asset(
            self.admin_user,
            {
                'category': self.category,
                'name': 'View Laptop',
                'serial_number': 'VIEW-SN-1',
                'inventory_number': 'VIEW-INV-1',
                'current_warehouse': self.warehouse,
            },
        )

    def asset_update_payload(self, asset, **overrides):
        payload = {
            'category': asset.category_id,
            'name': asset.name,
            'description': asset.description or '',
            'brand': asset.brand or '',
            'model': asset.model or '',
            'serial_number': asset.serial_number or '',
            'inventory_number': asset.inventory_number or '',
            'current_warehouse': asset.current_warehouse_id,
        }
        payload.update(overrides)
        return payload

    def test_asset_update_view_records_changed_fields(self):
        asset = self.create_asset()
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:asset_update', args=[asset.pk]),
            self.asset_update_payload(asset, name='View Laptop Renamed'),
        )
        self.assertEqual(response.status_code, 302)
        version = AssetVersion.objects.filter(asset=asset).order_by('-version_number').first()
        self.assertEqual(
            version.changed_fields.get('name'),
            {'before': 'View Laptop', 'after': 'View Laptop Renamed'},
        )
        audit = AssetAuditLog.objects.filter(
            entity_type='asset',
            entity_id=str(asset.pk),
            action='update',
        ).latest('created_at')
        self.assertEqual(audit.before['name'], 'View Laptop')
        self.assertEqual(audit.after['name'], 'View Laptop Renamed')

    def test_asset_update_view_records_cost_change(self):
        asset = self.create_asset()
        self.admin.is_asset_cost_manager = True
        self.admin.save(update_fields=('is_asset_cost_manager',))
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:asset_update', args=[asset.pk]),
            self.asset_update_payload(asset, acquisition_cost='150.00'),
        )
        self.assertEqual(response.status_code, 302)
        asset.refresh_from_db()
        self.assertEqual(asset.acquisition_cost, Decimal('150.00'))
        self.assertIsNotNone(asset.cost_updated_at)
        self.assertEqual(asset.cost_updated_by, self.admin_user)
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='cost',
                entity_id=str(asset.pk),
                action='cost_change',
            ).exists()
        )

    def test_asset_update_view_warehouse_change_creates_transfer(self):
        asset = self.create_asset()
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:asset_update', args=[asset.pk]),
            self.asset_update_payload(asset, current_warehouse=self.secondary_warehouse.pk),
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            WarehouseMovement.objects.filter(
                asset=asset,
                movement_type='transfer',
                from_warehouse=self.warehouse,
                to_warehouse=self.secondary_warehouse,
            ).exists()
        )

    def test_asset_update_view_rejects_warehouse_change_with_active_assignment(self):
        asset = self.create_asset()
        services.assign_asset(self.admin_user, asset, self.plain_employee, self.location)
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:asset_update', args=[asset.pk]),
            self.asset_update_payload(asset, current_warehouse=self.secondary_warehouse.pk),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Return or reassign the active assignment')
        asset.refresh_from_db()
        self.assertEqual(asset.current_warehouse, self.warehouse)

    def create_scope_employees(self):
        Employee.objects.create(
            employeeID=9205,
            first_name='Outside',
            last_name='Person',
            Location=self.other_location,
            is_active=True,
        )
        linked = Employee.objects.create(
            employeeID=9206,
            first_name='Linked',
            last_name='Person',
            Location=self.other_location,
            is_active=True,
        )
        employeeLocation.objects.create(employeeID=linked, LocationID=self.location)

    def test_manager_assign_form_lists_only_location_employees(self):
        asset = self.create_asset()
        self.create_scope_employees()
        self.client.force_login(self.manager_user)
        response = self.client.get(reverse('assets:assign_asset', args=[asset.pk]))
        self.assertContains(response, 'View, User')
        self.assertContains(response, 'Linked, Person')
        self.assertNotContains(response, 'Outside, Person')

    def test_admin_assign_form_lists_all_employees(self):
        asset = self.create_asset()
        self.create_scope_employees()
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:assign_asset', args=[asset.pk]))
        self.assertContains(response, 'Outside, Person')

    def test_manager_report_filters_list_only_own_location(self):
        self.create_scope_employees()
        self.client.force_login(self.manager_user)
        response = self.client.get(reverse('assets:report_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'View User')
        self.assertNotContains(response, 'Outside Person')
        self.assertNotContains(response, 'View Other')

    def test_admin_report_filters_list_all_locations(self):
        self.create_scope_employees()
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:report_list'))
        self.assertContains(response, 'Outside Person')
        self.assertContains(response, 'View Other')

    def test_required_field_error_is_shown_below_its_field(self):
        asset = self.create_asset()
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:assign_asset', args=[asset.pk]),
            {'location': self.location.pk, 'assigned_at': '2026-01-01T10:00'},
        )
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertEqual(html.count('This field is required.'), 1)
        error_at = html.index('This field is required.')
        self.assertLess(html.index('id="id_employee"'), error_at)
        self.assertLess(error_at, html.index('for="id_location"'))

    def assert_submenu_open(self, response, submenu_id):
        self.assertContains(response, f'show" id="{submenu_id}"', status_code=response.status_code)

    def test_setup_menu_stays_open_after_renewing_capture_token(self):
        device, _ = services.issue_capture_device(
            self.plain_user,
            'View Laptop',
            'view-laptop-001',
            created_by=self.admin_user,
        )
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:capture_device_renew', args=[device.pk]),
            {'expires_in': '30'},
        )
        self.assertEqual(response.status_code, 200)
        self.assert_submenu_open(response, 'assetInvSetupSubmenu')

    def test_inventory_menu_stays_open_on_photo_and_consumable_report(self):
        asset = self.create_asset()
        self.client.force_login(self.admin_user)
        for url in (
            reverse('assets:asset_photo_add', args=[asset.pk]),
            reverse('assets:consumable_report'),
        ):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
            self.assert_submenu_open(response, 'assetInvInventorySubmenu')

    def test_forbidden_page_keeps_menu_and_way_back(self):
        self.client.force_login(self.plain_user)
        response = self.client.get(reverse('assets:warehouse_list'))
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, '403.html')
        self.assertContains(response, 'Access denied', status_code=403)
        self.assertContains(
            response,
            'You do not have permission to manage asset inventory.',
            status_code=403,
        )
        self.assertContains(response, 'Asset Inventory', status_code=403)
        self.assertContains(response, f'href="{reverse("assets:dashboard")}"', status_code=403)
        self.assertContains(response, 'href="/home/"', status_code=403)

    RESTRICTED_MENU_URLS = (
        'assets:warehouse_list',
        'assets:category_list',
        'assets:capture_device_list',
        'assets:consumable_material_list',
        'assets:cost_manager_list',
        'assets:provider_list',
    )

    def create_read_only_user(self, **employee_flags):
        readonly_user = User.objects.create_user(
            username='view-readonly',
            password='test',
            is_staff=True,
        )
        Employee.objects.create(
            employeeID=9207,
            first_name='View',
            last_name='Readonly',
            Location=self.location,
            user=readonly_user,
            is_admin=True,
            is_read_only=True,
            **employee_flags,
        )
        return readonly_user

    def test_read_only_can_view_and_export_reports_without_cost(self):
        self.create_asset()
        readonly_user = self.create_read_only_user(is_asset_cost_manager=True)
        self.client.force_login(readonly_user)
        response = self.client.get(reverse('assets:report_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'View Laptop')
        self.assertNotContains(response, 'Acquisition cost')
        csv_response = self.client.get(reverse('assets:report_export'))
        self.assertEqual(csv_response.status_code, 200)
        self.assertNotIn(b'Acquisition cost', csv_response.content)
        self.assertIn(b'View Laptop', csv_response.content)
        for name in ('assets:report_export_excel', 'assets:report_export_pdf'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_read_only_menu_hides_screens_it_cannot_open(self):
        readonly_user = self.create_read_only_user()
        self.client.force_login(readonly_user)
        response = self.client.get(reverse('assets:dashboard'))
        self.assertEqual(response.status_code, 200)
        for name in self.RESTRICTED_MENU_URLS:
            url = reverse(name)
            self.assertNotContains(response, f'href="{url}"', msg_prefix=name)
            self.assertEqual(self.client.get(url).status_code, 403, name)
        self.assertContains(response, f'href="{reverse("assets:asset_list")}"')
        self.assertContains(response, f'href="{reverse("assets:consumable_lot_list")}"')
        self.assertContains(response, f'href="{reverse("assets:report_list")}"')

    def test_admin_menu_shows_restricted_screens(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:dashboard'))
        for name in self.RESTRICTED_MENU_URLS:
            self.assertContains(response, f'href="{reverse(name)}"', msg_prefix=name)

    def create_admin_employees(self, names):
        employees = []
        for index, (first, last) in enumerate(names):
            user = User.objects.create_user(username=f'cost-list-{index}', password='test')
            employees.append(
                Employee.objects.create(
                    employeeID=9600 + index,
                    first_name=first,
                    last_name=last,
                    Location=self.other_location,
                    user=user,
                    is_admin=True,
                )
            )
        return employees

    def test_cost_manager_list_is_paginated_and_searchable(self):
        self.create_admin_employees([('Cost', f'Person {index:02d}') for index in range(30)] + [('Zelda', 'Finder')])
        self.client.force_login(self.admin_user)
        first_page = self.client.get(reverse('assets:cost_manager_list'))
        self.assertEqual(len(first_page.context['employees']), 10)
        self.assertEqual(first_page.context['employees'].paginator.count, 32)
        by_name = self.client.get(reverse('assets:cost_manager_list'), {'search': 'zelda fin'})
        self.assertEqual([employee.first_name for employee in by_name.context['employees']], ['Zelda'])
        by_location = self.client.get(reverse('assets:cost_manager_list'), {'search': 'View Other'})
        self.assertEqual(by_location.context['employees'].paginator.count, 31)

    def test_cost_manager_toggle_returns_to_same_search_and_page(self):
        target = self.create_admin_employees([('Zelda', 'Finder')])[0]
        self.admin.is_superAdmin = True
        self.admin.save(update_fields=('is_superAdmin',))
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:cost_manager_toggle', args=[target.pk]),
            {'return_search': 'zelda', 'return_page': '2'},
        )
        self.assertRedirects(
            response,
            f'{reverse("assets:cost_manager_list")}?search=zelda&page=2',
            fetch_redirect_response=False,
        )
        unsafe = self.client.post(
            reverse('assets:cost_manager_toggle', args=[target.pk]),
            {'return_page': '//evil.example'},
        )
        self.assertRedirects(unsafe, reverse('assets:cost_manager_list'), fetch_redirect_response=False)

    def test_admin_without_cost_permission_cannot_grant_it_to_self(self):
        self.client.force_login(self.admin_user)
        list_response = self.client.get(reverse('assets:cost_manager_list'))
        self.assertNotContains(
            list_response,
            reverse('assets:cost_manager_toggle', args=[self.admin.pk]),
        )
        response = self.client.post(reverse('assets:cost_manager_toggle', args=[self.admin.pk]))
        self.assertEqual(response.status_code, 302)
        self.admin.refresh_from_db()
        self.assertFalse(self.admin.is_asset_cost_manager)

    def test_category_update_view_records_before_values(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:category_update', args=[self.category.pk]),
            {
                'code': self.category.code,
                'name': 'Computer View Renamed',
                'kind': self.category.kind,
                'description': '',
                'requires_serial': 'on',
                'requires_inventory_number': 'on',
                'requires_technical_sheet': 'on',
                'is_active': 'on',
            },
        )
        self.assertEqual(response.status_code, 302)
        audit = AssetAuditLog.objects.filter(
            entity_id=str(self.category.pk),
            action='update',
            reason='Asset category updated',
        ).latest('created_at')
        self.assertEqual(audit.before['name'], 'Computer View')
        self.assertEqual(audit.after['name'], 'Computer View Renamed')

    def warehouse_update_payload(self, warehouse, **overrides):
        payload = {
            'code': warehouse.code,
            'name': warehouse.name,
            'warehouse_type': warehouse.warehouse_type,
            'parent': warehouse.parent_id or '',
            'address': warehouse.address or '',
            'is_active': 'on',
        }
        if warehouse.is_central:
            payload['is_central'] = 'on'
        payload.update(overrides)
        return {key: value for key, value in payload.items() if value is not None}

    def test_warehouse_update_view_records_before_values(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:warehouse_update', args=[self.secondary_warehouse.pk]),
            self.warehouse_update_payload(self.secondary_warehouse, name='Secondary View Renamed'),
        )
        self.assertEqual(response.status_code, 302)
        audit = AssetAuditLog.objects.filter(
            entity_type='warehouse',
            entity_id=str(self.secondary_warehouse.pk),
            action='update',
        ).latest('created_at')
        self.assertEqual(audit.before['name'], 'Secondary View')
        self.assertEqual(audit.after['name'], 'Secondary View Renamed')

    def test_warehouse_update_view_rejects_deactivation_with_active_assets(self):
        Asset.objects.create(
            category=self.category,
            name='Stored Laptop',
            current_warehouse=self.secondary_warehouse,
        )
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:warehouse_update', args=[self.secondary_warehouse.pk]),
            self.warehouse_update_payload(self.secondary_warehouse, is_active=None),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Move or retire active assets before deactivating this warehouse.')
        self.secondary_warehouse.refresh_from_db()
        self.assertTrue(self.secondary_warehouse.is_active)

    def test_dashboard_renders_for_admin(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Asset Inventory')

    def test_dashboard_summary_cards_link_to_matching_lists(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:dashboard'))
        asset_list = reverse('assets:asset_list')
        assignment_list = reverse('assets:assignment_list')
        for href in (
            asset_list,
            f'{asset_list}?status=available',
            f'{asset_list}?status=assigned',
            f'{asset_list}?status=discontinued_retired',
            assignment_list,
            f'{assignment_list}?scope=pending',
        ):
            self.assertContains(response, f'class="assets-kpi-link" href="{href}"')

    def test_dashboard_shows_pending_review_notice_only_to_asset_managers(self):
        Asset.objects.create(
            category=self.category,
            name='Captured draft',
            serial_number='DASH-DRAFT-1',
            current_warehouse=self.warehouse,
            needs_review=True,
        )
        review_href = f'{reverse("assets:asset_list")}?review=pending'
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:dashboard'))
        self.assertContains(response, review_href)
        self.assertContains(response, '1 captured asset needs review')
        self.client.force_login(self.manager_user)
        response = self.client.get(reverse('assets:dashboard'))
        self.assertNotContains(response, review_href)

    def test_dashboard_pending_returns_show_termination_oldest_first(self):
        other_user = User.objects.create_user(username='view-other', password='test')
        other_employee = Employee.objects.create(
            employeeID=9204,
            first_name='View',
            last_name='Other',
            Location=self.location,
            user=other_user,
        )
        today = timezone.localdate()
        cases = (
            (self.plain_employee, 'DASH-PEND-1', (today - timedelta(days=3)).isoformat()),
            (other_employee, 'DASH-PEND-2', (today - timedelta(days=40)).isoformat()),
        )
        for employee, serial, termination in cases:
            asset = Asset.objects.create(
                category=self.category,
                name=f'Pending {serial}',
                serial_number=serial,
                current_warehouse=self.warehouse,
            )
            services.assign_asset(self.admin_user, asset, employee, location=self.location)
            employee.is_active = False
            employee.termination_date = termination
            employee.save(update_fields=('is_active', 'termination_date'))
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:dashboard'))
        pending = response.context['pending_returns']
        self.assertEqual([item.asset.serial_number for item in pending], ['DASH-PEND-2', 'DASH-PEND-1'])
        self.assertEqual([item.days_since_termination for item in pending], [40, 3])
        self.assertContains(response, cases[1][2])
        self.assertContains(response, '40 days')

    def test_dashboard_states_data_scope_by_role(self):
        self.client.force_login(self.admin_user)
        self.assertContains(self.client.get(reverse('assets:dashboard')), 'Showing all locations.')
        self.client.force_login(self.manager_user)
        self.assertContains(
            self.client.get(reverse('assets:dashboard')),
            'Showing View Main and available stock in central warehouses.',
        )
        self.client.force_login(self.plain_user)
        self.assertContains(self.client.get(reverse('assets:dashboard')), 'Showing your active assignments.')

    def test_asset_list_filters_discontinued_and_retired_together(self):
        Asset.objects.bulk_create(
            [
                Asset(category=self.category, name=f'Status {status}', status=status, current_warehouse=self.warehouse)
                for status in ('available', 'assigned', 'discontinued', 'retired', 'maintenance')
            ]
        )
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:asset_list'), {'status': 'discontinued_retired'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            sorted(asset.name for asset in response.context['assets']),
            ['Status discontinued', 'Status retired'],
        )
        self.assertContains(response, '<option value="discontinued_retired" selected>Discontinued / retired</option>')

    def test_asset_list_and_detail_render(self):
        asset = self.create_asset()
        self.client.force_login(self.admin_user)
        list_response = self.client.get(reverse('assets:asset_list'))
        self.assertEqual(list_response.status_code, 200)
        self.assertContains(list_response, asset.name)
        detail_response = self.client.get(reverse('assets:asset_detail', args=[asset.pk]))
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, asset.name)

    def test_asset_list_is_paginated(self):
        Asset.objects.bulk_create(
            [
                Asset(
                    category=self.category,
                    name=f'Paged Asset {index:02d}',
                    current_warehouse=self.warehouse,
                )
                for index in range(30)
            ]
        )
        self.client.force_login(self.admin_user)
        first_page = self.client.get(reverse('assets:asset_list'))
        self.assertEqual(first_page.status_code, 200)
        self.assertEqual(len(first_page.context['assets']), 10)
        third_page = self.client.get(reverse('assets:asset_list'), {'page': '3'})
        self.assertEqual(third_page.status_code, 200)
        self.assertEqual(len(third_page.context['assets']), 10)

    def test_every_asset_table_shows_ten_rows_per_page(self):
        self.client.force_login(self.admin_user)
        for name in (
            'asset_list',
            'assignment_list',
            'uniform_list',
            'vehicle_list',
            'provider_list',
            'consumable_material_list',
            'consumable_lot_list',
            'consumable_reconciliation',
            'consumable_report',
            'cost_manager_list',
            'report_list',
            'category_list',
            'warehouse_list',
            'capture_device_list',
            'my_assets',
        ):
            response = self.client.get(reverse(f'assets:{name}'))
            self.assertEqual(response.status_code, 200, name)
            self.assertEqual(response.context['pager']['page_obj'].paginator.per_page, 10, name)

    def test_asset_detail_paginates_each_history_table_separately(self):
        asset = self.create_asset()
        for index in range(12):
            target = self.secondary_warehouse if index % 2 == 0 else self.warehouse
            services.move_asset(self.admin_user, asset, target, f'Move {index}')
            asset.refresh_from_db()
        self.client.force_login(self.admin_user)
        url = reverse('assets:asset_detail', args=[asset.pk])
        first = self.client.get(url)
        self.assertEqual(len(first.context['movements']), 10)
        self.assertGreater(first.context['movements'].paginator.count, 10)
        self.assertContains(first, 'movements_page=2')
        second = self.client.get(url, {'movements_page': '2'})
        self.assertEqual(second.context['movements'].number, 2)
        self.assertEqual(second.context['assignments'].number, 1)
        self.assertFalse(second.context['history_active'])
        history = self.client.get(url, {'versions_page': '1'})
        self.assertTrue(history.context['history_active'])

    def test_asset_detail_pages_through_every_version(self):
        asset = self.create_asset()
        start = AssetVersion.objects.filter(asset=asset).count() + 1
        AssetVersion.objects.bulk_create(
            [AssetVersion(asset=asset, version_number=number) for number in range(start, start + 60)]
        )
        total = AssetVersion.objects.filter(asset=asset).count()
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:asset_detail', args=[asset.pk]), {'versions_page': '7'})
        self.assertEqual(response.context['versions'].paginator.count, total)
        self.assertEqual(response.context['current_version'].version_number, start + 59)
        self.assertTrue(len(response.context['versions']) > 0)

    def test_invalid_page_numbers_fall_back_to_a_valid_page(self):
        self.client.force_login(self.admin_user)
        for page in ('abc', '-1', '9999'):
            response = self.client.get(reverse('assets:category_list'), {'page': page})
            self.assertEqual(response.status_code, 200, page)

    def test_pagination_elides_distant_pages(self):
        Asset.objects.bulk_create(
            [
                Asset(category=self.category, name=f'Many Asset {index:03d}', current_warehouse=self.warehouse)
                for index in range(10 * 12)
            ]
        )
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:asset_list'), {'page': '6'})
        self.assertContains(response, 'page=1"')
        self.assertContains(response, 'page=12"')
        self.assertNotContains(response, 'page=3"')
        self.assertContains(response, 'page=4"')
        self.assertContains(response, '<span class="page-link">…</span>', count=2)

    def test_asset_create_post(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:asset_create'),
            {
                'category': self.category.pk,
                'name': 'Posted Laptop',
                'serial_number': 'POST-SN-1',
                'inventory_number': 'POST-INV-1',
                'current_warehouse': self.warehouse.pk,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Asset.objects.filter(name='Posted Laptop').exists())

    def test_category_list_forbidden_for_manager(self):
        self.client.force_login(self.manager_user)
        response = self.client.get(reverse('assets:category_list'))
        self.assertEqual(response.status_code, 403)

    def test_my_assets_renders_for_plain_employee(self):
        self.client.force_login(self.plain_user)
        response = self.client.get(reverse('assets:my_assets'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'My Assets')

    def test_manager_assign_view_denies_secondary_asset(self):
        asset = self.create_asset()
        services.move_asset(
            self.admin_user,
            asset,
            self.secondary_warehouse,
            'Move to secondary',
        )
        self.client.force_login(self.manager_user)
        response = self.client.get(reverse('assets:assign_asset', args=[asset.pk]))
        self.assertEqual(response.status_code, 403)

    def test_manager_return_view_denies_outside_location(self):
        employeeLocation.objects.create(
            employeeID=self.plain_employee,
            LocationID=self.other_location,
        )
        asset = self.create_asset()
        assignment = services.assign_asset(
            self.admin_user,
            asset,
            self.plain_employee,
            location=self.other_location,
        )
        self.client.force_login(self.manager_user)
        response = self.client.get(reverse('assets:assignment_return', args=[assignment.pk]))
        self.assertEqual(response.status_code, 403)

    def test_manager_return_view_allows_exact_location(self):
        asset = self.create_asset()
        assignment = services.assign_asset(
            self.admin_user,
            asset,
            self.plain_employee,
            location=self.location,
        )
        self.client.force_login(self.manager_user)
        response = self.client.get(reverse('assets:assignment_return', args=[assignment.pk]))
        self.assertEqual(response.status_code, 200)


    def test_capture_device_list_forbidden_for_manager(self):
        self.client.force_login(self.manager_user)
        response = self.client.get(reverse('assets:capture_device_list'))
        self.assertEqual(response.status_code, 403)

    def test_capture_script_download_for_admin(self):
        _, token = services.issue_capture_device(
            self.admin_user,
            'Script check',
            'script-check-001',
            created_by=self.admin_user,
        )
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:capture_script'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Disposition'], 'attachment; filename="capture-agent.cmd"')
        self.assertEqual(response['Cache-Control'], 'no-store')
        body = response.content.decode('ascii')
        self.assertIn('\r\n', body)
        self.assertNotIn('\n', body.replace('\r\n', ''))
        self.assertIn('http://testserver/assets/api/capture/', body)
        self.assertIn('Read-Host', body)
        self.assertNotIn(token, body)
        self.assertNotIn("$token = '", body)

    def test_capture_script_forbidden_for_non_admin(self):
        self.client.force_login(self.manager_user)
        self.assertEqual(self.client.get(reverse('assets:capture_script')).status_code, 403)

    def test_capture_device_page_links_script_and_steps(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:capture_device_list'))
        self.assertContains(response, reverse('assets:capture_script'))
        self.assertContains(response, 'Run capture-agent.cmd')

    def test_capture_device_issue_and_revoke(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:capture_device_list'),
            {
                'employee': self.admin.pk,
                'device_name': 'Admin workstation',
                'device_identifier': 'admin-workstation-001',
            },
        )
        self.assertEqual(response.status_code, 200)
        token = response.context['issued_token']
        self.assertTrue(token)
        self.assertContains(response, 'Token issued')
        device = CaptureDevice.objects.get(device_identifier='admin-workstation-001')
        self.assertEqual(device.user, self.admin_user)
        self.assertEqual(device.created_by, self.admin_user)
        self.assertGreater(device.expires_at, timezone.now() + timedelta(days=29))
        self.assertNotEqual(device.token_hash, token)
        self.assertEqual(services.authenticate_capture_device(token), device)

        revoke = self.client.post(
            reverse('assets:capture_device_revoke', args=[device.pk]),
        )
        self.assertEqual(revoke.status_code, 302)
        device.refresh_from_db()
        self.assertFalse(device.is_active)
        self.assertIsNone(services.authenticate_capture_device(token))

    def test_asset_detail_technical_tab_renders(self):
        asset = self.create_asset()
        ComputerAssetDetail.objects.update_or_create(
            asset=asset,
            defaults={
                'hostname': 'PC-VIEW-01',
                'os_name': 'Windows',
                'os_version': '11',
                'capture_source': 'agent',
                'agent_version': '1.2.3',
            },
        )
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:asset_detail', args=[asset.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Technical sheet')
        self.assertContains(response, 'PC-VIEW-01')
        self.assertContains(response, 'Get System Data')
        self.assertContains(response, 'Export PDF')
        self.assertContains(response, 'Version history')
        self.assertContains(response, 'Current v1')

    def test_technical_update_creates_version_and_preserves_inventory(self):
        asset = self.create_asset()
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:asset_detail', args=[asset.pk]),
            {
                'hostname': 'PC-UPDATED-01',
                'os_name': 'Windows',
                'os_version': '11 Pro',
                'architecture': 'x86_64',
                'processor': 'Intel i7',
                'cores': '8',
                'threads': '16',
                'ram_total_mb': '16384',
                'disks': '[{"model": "SSD", "size_gb": 512}]',
                'gpu': 'Intel Iris',
                'mac_addresses': '["AA:BB:CC:DD:EE:FF"]',
            },
        )
        self.assertEqual(response.status_code, 302)
        asset.refresh_from_db()
        self.assertEqual(asset.inventory_number, 'VIEW-INV-1')
        detail = ComputerAssetDetail.objects.get(asset=asset)
        self.assertEqual(detail.hostname, 'PC-UPDATED-01')
        self.assertEqual(detail.capture_source, 'manual')
        self.assertEqual(detail.cores, 8)
        versions = list(AssetVersion.objects.filter(asset=asset).order_by('version_number'))
        self.assertEqual(len(versions), 2)
        version = versions[-1]
        self.assertEqual(version.version_number, 2)
        self.assertEqual(version.source, 'manual')
        self.assertIn('hostname', version.changed_fields['technical'])
        self.assertEqual(
            version.snapshot['computer_detail']['hostname'],
            'PC-UPDATED-01',
        )
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='asset',
                entity_id=str(asset.pk),
                action='update',
            ).exists()
        )

    def test_technical_update_denied_for_plain_user(self):
        asset = self.create_asset()
        self.client.force_login(self.plain_user)
        response = self.client.post(
            reverse('assets:asset_detail', args=[asset.pk]),
            {'hostname': 'DENIED-PC'},
        )
        self.assertEqual(response.status_code, 403)
        detail = ComputerAssetDetail.objects.get(asset=asset)
        self.assertNotEqual(detail.hostname, 'DENIED-PC')

    def test_technical_pdf_export(self):
        asset = self.create_asset()
        ComputerAssetDetail.objects.update_or_create(
            asset=asset,
            defaults={
                'hostname': 'PC-PDF-01',
                'os_name': 'Windows',
                'capture_source': 'manual',
            },
        )
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:asset_technical_pdf', args=[asset.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertTrue(response.content.startswith(b'%PDF-'))
        self.assertIn('attachment;', response['Content-Disposition'])


class AssetReportTests(TestCase):
    def setUp(self):
        reset_seeded_catalogs()
        self.location = Locations.objects.create(LocationID=9301, name='Report Main')
        self.other_location = Locations.objects.create(LocationID=9302, name='Report Other')
        self.warehouse = Warehouse.objects.create(
            code='central-report',
            name='Central Report',
            warehouse_type='central',
            is_central=True,
        )
        self.secondary_warehouse = Warehouse.objects.create(
            code='secondary-report',
            name='Secondary Report',
            warehouse_type='secondary',
        )
        self.category = AssetCategory.objects.create(
            code='computer-report',
            name='Computer Report',
            kind='computer',
        )
        self.admin_user = User.objects.create_user(username='report-admin', password='test')
        self.admin = Employee.objects.create(
            employeeID=9301,
            first_name='Report',
            last_name='Admin',
            Location=self.location,
            user=self.admin_user,
            is_admin=True,
        )
        self.cost_admin_user = User.objects.create_user(username='report-cost-admin', password='test')
        self.cost_admin = Employee.objects.create(
            employeeID=9302,
            first_name='Report',
            last_name='Cost',
            Location=self.location,
            user=self.cost_admin_user,
            is_admin=True,
            is_asset_cost_manager=True,
        )
        self.manager_user = User.objects.create_user(username='report-manager', password='test')
        self.manager = Employee.objects.create(
            employeeID=9303,
            first_name='Report',
            last_name='Manager',
            Location=self.location,
            user=self.manager_user,
            is_manager=True,
        )
        self.plain_user = User.objects.create_user(username='report-user', password='test')
        self.plain_employee = Employee.objects.create(
            employeeID=9304,
            first_name='Report',
            last_name='User',
            Location=self.location,
            user=self.plain_user,
            is_active=True,
        )

    def create_asset(self, name='Report Laptop', serial='REPORT-SN-1', user=None, **overrides):
        data = {
            'category': self.category,
            'name': name,
            'serial_number': serial,
            'inventory_number': f'INV-{serial}',
            'current_warehouse': self.warehouse,
        }
        data.update(overrides)
        return services.create_asset(user or self.admin_user, data)

    def test_report_requires_report_role(self):
        self.client.force_login(self.plain_user)
        response = self.client.get(reverse('assets:report_list'))
        self.assertEqual(response.status_code, 403)

    def test_report_export_requires_report_role(self):
        self.client.force_login(self.plain_user)
        response = self.client.get(reverse('assets:report_export'))
        self.assertEqual(response.status_code, 403)

    def test_report_renders_and_filters(self):
        self.create_asset(name='Report Laptop')
        self.client.force_login(self.admin_user)
        response = self.client.get(
            reverse('assets:report_list'),
            {'status': 'available', 'category': self.category.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Report Laptop')
        empty_response = self.client.get(reverse('assets:report_list'), {'status': 'retired'})
        self.assertNotContains(empty_response, 'Report Laptop')

    def test_report_list_is_paginated_with_full_count(self):
        Asset.objects.bulk_create(
            [
                Asset(category=self.category, name=f'Paged Report {index:02d}', current_warehouse=self.warehouse)
                for index in range(30)
            ]
        )
        self.client.force_login(self.admin_user)
        first_page = self.client.get(reverse('assets:report_list'))
        self.assertEqual(len(first_page.context['rows']), 10)
        self.assertEqual(first_page.context['report_count'], 30)
        self.assertContains(first_page, '30 assets in the current report.')
        second_page = self.client.get(reverse('assets:report_list'), {'page': '2'})
        self.assertEqual([row['name'] for row in second_page.context['rows']][0], 'Paged Report 10')
        self.assertEqual(len(second_page.context['rows']), 10)

    def test_manager_report_is_scoped_to_visible_assets(self):
        self.create_asset(name='Central Laptop', serial='REPORT-SN-CENTRAL')
        secondary_asset = self.create_asset(name='Secondary Laptop', serial='REPORT-SN-SECONDARY')
        services.move_asset(
            self.admin_user,
            secondary_asset,
            self.secondary_warehouse,
            'Move to secondary',
        )
        self.client.force_login(self.manager_user)
        response = self.client.get(reverse('assets:report_list'))
        self.assertContains(response, 'Central Laptop')
        self.assertNotContains(response, 'Secondary Laptop')

    def test_csv_export_hides_cost_without_cost_permission(self):
        self.create_asset(
            name='Costly Laptop',
            serial='REPORT-SN-COST-HIDDEN',
            user=self.cost_admin_user,
            acquisition_cost=Decimal('1234.00'),
            replacement_cost=Decimal('1500.00'),
        )
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:report_export'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertNotIn('Acquisition cost', content)
        self.assertNotIn('1234.00', content)
        self.assertIn('Costly Laptop', content)

    def test_csv_export_includes_cost_with_cost_permission(self):
        self.create_asset(
            name='Costly Laptop',
            serial='REPORT-SN-COST-VISIBLE',
            user=self.cost_admin_user,
            acquisition_cost=Decimal('1234.00'),
            replacement_cost=Decimal('1500.00'),
        )
        self.client.force_login(self.cost_admin_user)
        response = self.client.get(reverse('assets:report_export'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn('Acquisition cost', content)
        self.assertIn('1234.00', content)
        self.assertIn('attachment; filename=', response['Content-Disposition'])
        self.assertIn('.csv', response['Content-Disposition'])

    def test_excel_export_returns_workbook(self):
        self.create_asset(name='Excel Laptop', serial='REPORT-SN-EXCEL')
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:report_export_excel'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/vnd.ms-excel')
        self.assertIn('.xls', response['Content-Disposition'])
        self.assertTrue(response.content.startswith(b'\xd0\xcf\x11\xe0'))

    def test_pdf_export_returns_pdf(self):
        self.create_asset(name='PDF Laptop', serial='REPORT-SN-PDF')
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:report_export_pdf'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('.pdf', response['Content-Disposition'])
        self.assertTrue(response.content.startswith(b'%PDF'))

    def test_excel_and_pdf_export_require_report_role(self):
        self.client.force_login(self.plain_user)
        excel_response = self.client.get(reverse('assets:report_export_excel'))
        pdf_response = self.client.get(reverse('assets:report_export_pdf'))
        self.assertEqual(excel_response.status_code, 403)
        self.assertEqual(pdf_response.status_code, 403)

    def test_pending_returns_show_safe_termination_date(self):
        asset = self.create_asset()
        services.assign_asset(
            self.admin_user,
            asset,
            self.plain_employee,
            location=self.location,
        )
        self.plain_employee.is_active = False
        self.plain_employee.termination_date = 'not-a-date'
        self.plain_employee.save(update_fields=('is_active', 'termination_date'))
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:assignment_list'), {'scope': 'pending'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No valid date')
        self.assertContains(response, asset.name)

    def test_excel_export_hides_cost_without_cost_permission(self):
        self.create_asset(
            name='Excel Cost Hidden',
            serial='REPORT-SN-EXCEL-HIDDEN',
            user=self.cost_admin_user,
            acquisition_cost=Decimal('1234.00'),
            replacement_cost=Decimal('1500.00'),
        )
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:report_export_excel'))
        content = response.content.decode('latin-1')
        self.assertNotIn('Acquisition cost', content)
        self.assertNotIn('1234.00', content)
        self.assertIn('Excel Cost Hidden', content)

    def test_excel_export_includes_cost_with_cost_permission(self):
        self.create_asset(
            name='Excel Cost Visible',
            serial='REPORT-SN-EXCEL-VISIBLE',
            user=self.cost_admin_user,
            acquisition_cost=Decimal('1234.00'),
            replacement_cost=Decimal('1500.00'),
        )
        self.client.force_login(self.cost_admin_user)
        response = self.client.get(reverse('assets:report_export_excel'))
        content = response.content.decode('latin-1')
        self.assertIn('Acquisition cost', content)
        self.assertIn('1234.00', content)


class AssetCaptureTests(TestCase):
    def setUp(self):
        reset_seeded_catalogs()
        self.user = User.objects.create_user(
            username='capture-agent-user',
            password='test-pass',
        )
        self.category = AssetCategory.objects.create(
            code='capture-computer',
            name='Capture Computer',
            kind='computer',
        )
        self.peripheral_category = AssetCategory.objects.create(
            code='capture-peripheral',
            name='Capture Peripheral',
            kind='peripheral',
        )
        self.warehouse = Warehouse.objects.create(
            code='capture-central',
            name='Capture Central',
            warehouse_type='central',
            is_central=True,
        )
        self.location = Locations.objects.create(LocationID=9501, name='Capture Main')
        self.admin_user = User.objects.create_user(username='capture-admin', password='test-pass')
        Employee.objects.create(
            employeeID=9501,
            first_name='Capture',
            last_name='Admin',
            Location=self.location,
            user=self.admin_user,
            is_admin=True,
        )
        self.device, self.token = services.issue_capture_device(
            self.user,
            'Agent workstation',
            'agent-workstation-001',
            created_by=self.admin_user,
        )

    def capture(self, payload, token='__default__'):
        token = self.token if token == '__default__' else token
        headers = {}
        if token:
            headers['HTTP_AUTHORIZATION'] = f'Bearer {token}'
        return self.client.post(
            reverse('assets:api_capture'),
            data=json.dumps(payload),
            content_type='application/json',
            **headers,
        )

    def payload(self, **overrides):
        payload = {
            'hostname': 'WS-AGENT-01',
            'serial_number': 'AGENT-SN-001',
            'os_name': 'Windows',
            'os_version': '11 Pro',
            'architecture': 'x86_64',
            'processor': 'Intel Core i7',
            'cores': 8,
            'threads': 16,
            'ram_total_mb': 16384,
            'disks': [{'model': 'NVMe', 'size_gb': 512}],
            'gpu': 'Intel Iris',
            'mac_addresses': ['AA:BB:CC:DD:EE:FF'],
            'agent_version': '1.0.0',
            'captured_at': '2026-01-01T10:00:00Z',
        }
        payload.update(overrides)
        return payload

    def test_capture_endpoint_uses_documented_path(self):
        self.assertEqual(reverse('assets:api_capture'), '/assets/api/capture/')

    def test_issue_capture_device_hashes_token_and_authenticates(self):
        self.assertEqual(len(self.device.token_hash), 64)
        self.assertNotEqual(self.device.token_hash, self.token)
        device = services.authenticate_capture_device(self.token)
        self.assertEqual(device, self.device)
        self.assertIsNotNone(device.last_seen_at)
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='capture_device',
                entity_id=str(self.device.pk),
                action='create',
            ).exists()
        )

    def test_revoke_capture_device_invalidates_token(self):
        services.revoke_capture_device(self.admin_user, self.device)
        self.device.refresh_from_db()
        self.assertFalse(self.device.is_active)
        self.assertIsNotNone(self.device.revoked_at)
        self.assertIsNone(services.authenticate_capture_device(self.token))
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='capture_device',
                entity_id=str(self.device.pk),
                action='revoke_token',
            ).exists()
        )

    def test_capture_endpoint_requires_token(self):
        response = self.capture(self.payload(), token=None)
        self.assertEqual(response.status_code, 401)

    def test_capture_endpoint_rejects_invalid_token(self):
        response = self.capture(self.payload(), token='not-a-real-token')
        self.assertEqual(response.status_code, 401)

    def test_capture_endpoint_rejects_revoked_token(self):
        services.revoke_capture_device(self.admin_user, self.device)
        response = self.capture(self.payload())
        self.assertEqual(response.status_code, 401)

    def test_capture_endpoint_creates_draft_asset(self):
        response = self.capture(self.payload())
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertTrue(data['created'])
        self.assertEqual(data['inventory_number'], '')
        asset = Asset.objects.get(pk=data['asset_id'])
        self.assertEqual(asset.serial_number, 'AGENT-SN-001')
        self.assertEqual(asset.inventory_number, '')
        self.assertEqual(asset.status, 'available')
        self.assertEqual(asset.category, self.category)
        self.assertEqual(asset.current_warehouse, self.warehouse)
        detail = ComputerAssetDetail.objects.get(asset=asset)
        self.assertEqual(detail.hostname, 'WS-AGENT-01')
        self.assertEqual(detail.capture_source, 'agent')
        self.assertEqual(detail.agent_version, '1.0.0')
        self.assertEqual(detail.raw_payload['serial_number'], 'AGENT-SN-001')
        self.assertEqual(AssetVersion.objects.filter(asset=asset, source='agent').count(), 1)
        self.assertEqual(
            WarehouseMovement.objects.filter(
                asset=asset,
                movement_type='entry',
            ).count(),
            1,
        )
        audit = AssetAuditLog.objects.get(
            entity_type='asset',
            entity_id=str(asset.pk),
            action='agent_capture',
        )
        self.assertEqual(audit.capture_device, self.device)
        self.assertEqual(audit.user, self.user)
        self.assertEqual(audit.after['agent_version'], '1.0.0')

    def test_capture_endpoint_updates_existing_asset_by_serial(self):
        first = self.capture(self.payload())
        self.assertEqual(first.status_code, 201)
        asset_id = first.json()['asset_id']
        second = self.capture(
            self.payload(
                hostname='WS-AGENT-02',
                os_version='11 Enterprise',
                agent_version='1.1.0',
            )
        )
        self.assertEqual(second.status_code, 200)
        self.assertFalse(second.json()['created'])
        self.assertEqual(second.json()['asset_id'], asset_id)
        self.assertEqual(Asset.objects.count(), 1)
        detail = ComputerAssetDetail.objects.get(asset_id=asset_id)
        self.assertEqual(detail.hostname, 'WS-AGENT-02')
        self.assertEqual(detail.os_version, '11 Enterprise')
        self.assertEqual(detail.agent_version, '1.1.0')
        self.assertEqual(
            AssetVersion.objects.filter(asset_id=asset_id, source='agent').count(),
            2,
        )

    def test_capture_endpoint_updates_existing_asset_by_id(self):
        asset = Asset.objects.create(
            category=self.category,
            name='Manual Computer',
            serial_number='MANUAL-SN-001',
            inventory_number='INV-001',
            current_warehouse=self.warehouse,
        )
        response = self.capture(self.payload(asset_id=asset.pk, serial_number='MANUAL-SN-001'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['created'])
        asset.refresh_from_db()
        self.assertEqual(asset.inventory_number, 'INV-001')
        detail = ComputerAssetDetail.objects.get(asset=asset)
        self.assertEqual(detail.capture_source, 'agent')
        self.assertEqual(detail.hostname, 'WS-AGENT-01')

    def test_capture_endpoint_rejects_inventory_and_cost_fields(self):
        response = self.capture(
            self.payload(inventory_number='INV-HACK', acquisition_cost='1.00')
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('inventory or cost fields', response.json()['error'])
        self.assertFalse(Asset.objects.exists())
        self.assertTrue(
            AssetAuditLog.objects.filter(
                action='denied',
                entity_type='capture_device',
                capture_device=self.device,
            ).exists()
        )

    def test_capture_response_reports_updated_and_missing_fields(self):
        response = self.capture(
            {
                'hostname': 'MINIMAL-PC',
                'serial_number': 'MINIMAL-SN-001',
            }
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data['errors'], [])
        self.assertIn('hostname', data['updated_fields'])
        self.assertIn('os_name', data['missing_fields'])
        self.assertIn('disks', data['missing_fields'])

    def test_capture_endpoint_rejects_non_computer_asset(self):
        asset = Asset.objects.create(
            category=self.peripheral_category,
            name='Mouse',
            serial_number='MOUSE-SN-001',
            current_warehouse=self.warehouse,
        )
        response = self.capture(self.payload(asset_id=asset.pk))
        self.assertEqual(response.status_code, 400)
        self.assertIn('computer or tablet', response.json()['error'])

    def computer_asset(self, serial):
        return Asset.objects.create(
            category=self.category,
            name='Existing computer',
            serial_number=serial,
            inventory_number='INV-CAP-1',
            current_warehouse=self.warehouse,
        )

    def test_capture_rejects_generic_serial_without_asset_id(self):
        before = Asset.objects.count()
        response = self.capture(self.payload(serial_number='To be filled by O.E.M.'))
        self.assertEqual(response.status_code, 400)
        self.assertIn('Send the asset_id', response.json()['error'])
        self.assertIn('(To be filled by O.E.M.)', response.json()['error'])
        self.assertEqual(Asset.objects.count(), before)
        self.assertTrue(
            AssetAuditLog.objects.filter(action='denied', capture_device=self.device).exists()
        )

    def test_capture_rejects_empty_serial_without_asset_id(self):
        before = Asset.objects.count()
        response = self.capture(self.payload(serial_number=''))
        self.assertEqual(response.status_code, 400)
        self.assertIn('(empty)', response.json()['error'])
        self.assertEqual(Asset.objects.count(), before)

    def test_capture_generic_serial_does_not_overwrite_other_asset(self):
        asset = self.computer_asset('Default string')
        ComputerAssetDetail.objects.create(asset=asset, hostname='ORIGINAL-PC')
        response = self.capture(self.payload(serial_number='Default string', hostname='OTHER-PC'))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(ComputerAssetDetail.objects.get(asset=asset).hostname, 'ORIGINAL-PC')

    def test_capture_generic_serial_with_asset_id_updates_asset(self):
        asset = self.computer_asset('Default string')
        response = self.capture(
            self.payload(serial_number='Default string', hostname='OTHER-PC', asset_id=asset.pk)
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ComputerAssetDetail.objects.get(asset=asset).hostname, 'OTHER-PC')

    def test_capture_matches_serial_ignoring_case_and_edges(self):
        asset = self.computer_asset('AGENT-SN-001')
        response = self.capture(self.payload(serial_number=' agent-sn-001 '))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['created'])
        self.assertEqual(response.json()['asset_id'], asset.pk)

    def test_issue_capture_device_requires_asset_admin(self):
        with self.assertRaises(services.AssetPermissionDenied):
            services.issue_capture_device(self.user, 'Rogue', 'rogue-001', created_by=self.user)
        self.assertFalse(CaptureDevice.objects.filter(device_identifier='rogue-001').exists())
        self.assertTrue(
            AssetAuditLog.objects.filter(entity_type='capture_device', action='denied', user=self.user).exists()
        )

    def test_revoke_capture_device_requires_asset_admin(self):
        with self.assertRaises(services.AssetPermissionDenied):
            services.revoke_capture_device(self.user, self.device)
        self.device.refresh_from_db()
        self.assertTrue(self.device.is_active)
        self.assertIsNone(self.device.revoked_at)
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='capture_device',
                entity_id=str(self.device.pk),
                action='denied',
                user=self.user,
            ).exists()
        )

    def test_issued_token_expires(self):
        device, token = services.issue_capture_device(
            self.user, 'Expiring', 'expiring-001', created_by=self.admin_user, expires_in_days=30
        )
        now = timezone.now()
        self.assertGreater(device.expires_at, now + timedelta(days=29))
        self.assertLessEqual(device.expires_at, now + timedelta(days=30))
        self.assertEqual(self.capture(self.payload(), token=token).status_code, 201)
        device.expires_at = now - timedelta(minutes=1)
        device.save(update_fields=('expires_at',))
        self.assertTrue(device.is_expired(timezone.now()))
        self.assertEqual(self.capture(self.payload(), token=token).status_code, 401)

    def test_issue_capture_device_defaults_to_thirty_days(self):
        device, _ = services.issue_capture_device(
            self.user, 'Default expiry', 'default-expiry-001', created_by=self.admin_user
        )
        self.assertGreater(device.expires_at, timezone.now() + timedelta(days=29))

    def test_token_without_expiry_keeps_working(self):
        device, token = services.issue_capture_device(
            self.user, 'No expiry', 'no-expiry-001', created_by=self.admin_user, expires_in_days=None
        )
        self.assertIsNone(device.expires_at)
        self.assertFalse(device.is_expired(timezone.now()))
        self.assertEqual(self.capture(self.payload(), token=token).status_code, 201)

    def test_capture_device_list_shows_expiry(self):
        self.device.expires_at = timezone.now() - timedelta(days=1)
        self.device.save(update_fields=('expires_at',))
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:capture_device_list'))
        self.assertContains(response, 'Expires')
        self.assertContains(response, 'Expired')

    def expire_device(self):
        self.device.expires_at = timezone.now() - timedelta(days=1)
        self.device.save(update_fields=('expires_at',))

    def test_renew_expired_device_issues_new_token(self):
        self.expire_device()
        device, token = services.renew_capture_device(self.admin_user, self.device, expires_in_days=7)
        self.assertNotEqual(token, self.token)
        self.assertTrue(device.is_active)
        self.assertIsNone(device.revoked_at)
        self.assertGreater(device.expires_at, timezone.now() + timedelta(days=6))
        self.assertLessEqual(device.expires_at, timezone.now() + timedelta(days=7))
        self.assertEqual(self.capture(self.payload(), token=self.token).status_code, 401)
        self.assertEqual(self.capture(self.payload(), token=token).status_code, 201)
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='capture_device',
                entity_id=str(self.device.pk),
                action='update',
                reason='Capture device token renewed',
                user=self.admin_user,
            ).exists()
        )

    def test_renew_revoked_device_reactivates_without_expiry(self):
        services.revoke_capture_device(self.admin_user, self.device)
        device, token = services.renew_capture_device(self.admin_user, self.device, expires_in_days=None)
        self.assertTrue(device.is_active)
        self.assertIsNone(device.revoked_at)
        self.assertIsNone(device.expires_at)
        self.assertEqual(services.authenticate_capture_device(token), device)

    def test_renew_capture_device_requires_asset_admin(self):
        self.expire_device()
        old_hash = self.device.token_hash
        with self.assertRaises(services.AssetPermissionDenied):
            services.renew_capture_device(self.user, self.device)
        self.device.refresh_from_db()
        self.assertEqual(self.device.token_hash, old_hash)
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='capture_device',
                entity_id=str(self.device.pk),
                action='denied',
                user=self.user,
            ).exists()
        )

    def test_renew_rejects_inactive_device_owner(self):
        self.user.is_active = False
        self.user.save(update_fields=('is_active',))
        with self.assertRaisesMessage(services.AssetValidationError, 'active user'):
            services.renew_capture_device(self.admin_user, self.device)

    def test_capture_device_renew_view_shows_new_token(self):
        self.expire_device()
        self.client.force_login(self.admin_user)
        renew_url = reverse('assets:capture_device_renew', args=[self.device.pk])
        self.assertContains(self.client.get(reverse('assets:capture_device_list')), renew_url)
        response = self.client.post(renew_url, {'expires_in': '90'})
        self.assertEqual(response.status_code, 200)
        token = response.context['issued_token']
        self.assertContains(response, 'Token issued for Agent workstation')
        self.device.refresh_from_db()
        self.assertGreater(self.device.expires_at, timezone.now() + timedelta(days=89))
        self.assertEqual(services.authenticate_capture_device(token), self.device)

    def test_capture_device_renew_view_forbidden_for_non_admin(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('assets:capture_device_renew', args=[self.device.pk]), {'expires_in': '30'})
        self.assertEqual(response.status_code, 403)

    def test_capture_device_form_issues_with_selected_expiry(self):
        employee = Employee.objects.create(
            employeeID=9502,
            first_name='Form',
            last_name='Tech',
            Location=self.location,
            user=User.objects.create_user(username='capture-tech', password='test-pass'),
            is_active=True,
        )
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:capture_device_list'),
            {
                'employee': employee.pk,
                'device_name': 'Never laptop',
                'device_identifier': 'never-001',
                'expires_in': 'never',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(CaptureDevice.objects.get(device_identifier='never-001').expires_at)


    def test_capture_with_asset_id_rejects_serial_mismatch(self):
        asset = self.computer_asset('REAL-SN-A')
        ComputerAssetDetail.objects.create(asset=asset, hostname='ORIGINAL-PC')
        response = self.capture(self.payload(asset_id=asset.pk, serial_number='REAL-SN-B', hostname='OTHER-PC'))
        self.assertEqual(response.status_code, 400)
        self.assertIn('does not match asset', response.json()['error'])
        self.assertIn('REAL-SN-B', response.json()['error'])
        self.assertEqual(ComputerAssetDetail.objects.get(asset=asset).hostname, 'ORIGINAL-PC')
        audit = AssetAuditLog.objects.get(action='denied', capture_device=self.device)
        self.assertEqual(audit.after['code'], 'serial_mismatch')

    def test_capture_with_asset_id_accepts_matching_serial_ignoring_case(self):
        asset = self.computer_asset('REAL-SN-A')
        response = self.capture(self.payload(asset_id=asset.pk, serial_number=' real-sn-a '))
        self.assertEqual(response.status_code, 200)

    def test_capture_with_asset_id_fills_missing_serial(self):
        asset = self.computer_asset('')
        response = self.capture(self.payload(asset_id=asset.pk, serial_number='NEW-SN-1'))
        self.assertEqual(response.status_code, 200)
        asset.refresh_from_db()
        self.assertEqual(asset.serial_number, 'NEW-SN-1')
        audit = AssetAuditLog.objects.get(action='agent_capture', entity_id=str(asset.pk))
        self.assertEqual(audit.after['serial_number'], 'NEW-SN-1')

    def test_capture_with_asset_id_rejects_serial_of_other_asset(self):
        asset = self.computer_asset('')
        other = Asset.objects.create(
            category=self.category,
            name='Other computer',
            serial_number='TAKEN-SN-1',
            inventory_number='INV-CAP-2',
            current_warehouse=self.warehouse,
        )
        response = self.capture(self.payload(asset_id=asset.pk, serial_number='taken-sn-1'))
        self.assertEqual(response.status_code, 400)
        self.assertIn(f'asset #{other.pk}', response.json()['error'])
        asset.refresh_from_db()
        self.assertEqual(asset.serial_number, '')
        self.assertFalse(ComputerAssetDetail.objects.filter(asset=asset).exists())

    def test_capture_with_asset_id_keeps_generic_serial_unregistered(self):
        asset = self.computer_asset('')
        response = self.capture(self.payload(asset_id=asset.pk, serial_number='To be filled by O.E.M.'))
        self.assertEqual(response.status_code, 200)
        asset.refresh_from_db()
        self.assertEqual(asset.serial_number, '')

    def test_capture_keeps_existing_values_when_fields_come_empty(self):
        asset = self.computer_asset('AGENT-SN-001')
        ComputerAssetDetail.objects.create(
            asset=asset,
            hostname='OLD-PC',
            gpu='Old GPU',
            ram_total_mb=8192,
            disks=[{'model': 'SSD', 'size_gb': 256}],
        )
        response = self.capture(self.payload(hostname='NEW-PC', gpu='', ram_total_mb=None, disks=[]))
        self.assertEqual(response.status_code, 200)
        detail = ComputerAssetDetail.objects.get(asset=asset)
        self.assertEqual(detail.hostname, 'NEW-PC')
        self.assertEqual(detail.gpu, 'Old GPU')
        self.assertEqual(detail.ram_total_mb, 8192)
        self.assertEqual(detail.disks, [{'model': 'SSD', 'size_gb': 256}])
        self.assertNotIn('gpu', response.json()['updated_fields'])

class AssetDraftReviewTests(TestCase):
    def setUp(self):
        reset_seeded_catalogs()
        self.location = Locations.objects.create(LocationID=9401, name='Review Main')
        self.warehouse = Warehouse.objects.create(
            code='review-central',
            name='Review Central',
            warehouse_type='central',
            is_central=True,
        )
        self.category = AssetCategory.objects.create(
            code='review-computer',
            name='Review Computer',
            kind='computer',
            requires_inventory_number=False,
        )
        self.admin_user = User.objects.create_user(username='review-admin', password='test')
        self.admin = Employee.objects.create(
            employeeID=9401,
            first_name='Review',
            last_name='Admin',
            Location=self.location,
            user=self.admin_user,
            is_admin=True,
        )
        self.employee = Employee.objects.create(
            employeeID=9402,
            first_name='Review',
            last_name='Employee',
            Location=self.location,
            is_active=True,
        )
        self.device, _ = services.issue_capture_device(
            self.admin_user,
            'Review agent',
            'review-agent-001',
            created_by=self.admin_user,
        )

    def draft(self, serial='DRAFT-SN-1'):
        asset, created, _ = services.capture_asset(
            self.device,
            {'serial_number': serial, 'hostname': 'DRAFT-PC'},
        )
        self.assertTrue(created)
        return asset

    def regular_asset(self):
        return Asset.objects.create(
            category=self.category,
            name='Regular computer',
            serial_number='REGULAR-SN-1',
            inventory_number='REG-INV-1',
            current_warehouse=self.warehouse,
        )

    def test_agent_draft_is_marked_for_review(self):
        asset = self.draft()
        asset.refresh_from_db()
        self.assertTrue(asset.needs_review)

    def test_agent_update_does_not_mark_existing_asset(self):
        asset = self.regular_asset()
        services.capture_asset(self.device, {'serial_number': 'REGULAR-SN-1', 'hostname': 'REG-PC'})
        asset.refresh_from_db()
        self.assertFalse(asset.needs_review)

    def test_update_with_inventory_number_clears_review(self):
        asset = self.draft()
        services.update_asset(self.admin_user, asset, {'inventory_number': 'INV-9'})
        asset.refresh_from_db()
        self.assertFalse(asset.needs_review)
        audit = AssetAuditLog.objects.filter(
            entity_type='asset',
            entity_id=str(asset.pk),
            action='update',
        ).latest('id')
        self.assertIs(audit.before['needs_review'], True)
        self.assertIs(audit.after['needs_review'], False)

    def test_update_without_inventory_number_keeps_review(self):
        asset = self.draft()
        services.update_asset(self.admin_user, asset, {'name': 'Renamed draft'})
        asset.refresh_from_db()
        self.assertTrue(asset.needs_review)

    def test_asset_list_filters_pending_review(self):
        draft = self.draft()
        regular = self.regular_asset()
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:asset_list'), {'review': 'pending'})
        self.assertEqual(response.status_code, 200)
        listed = [asset.pk for asset in response.context['assets']]
        self.assertIn(draft.pk, listed)
        self.assertNotIn(regular.pk, listed)
        self.assertContains(response, 'Pending review')

    def test_asset_detail_shows_pending_review_badge(self):
        draft = self.draft()
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:asset_detail', args=[draft.pk]))
        self.assertContains(response, 'Pending review')

    def test_cannot_assign_asset_pending_review(self):
        draft = self.draft()
        with self.assertRaisesMessage(
            services.AssetValidationError,
            'Complete the inventory number before assigning this asset.',
        ):
            services.assign_asset(self.admin_user, draft, self.employee, self.location)
        draft.refresh_from_db()
        self.assertEqual(draft.status, 'available')

    def test_retired_or_inactive_drafts_are_not_pending(self):
        retired = self.draft('DRAFT-SN-R')
        Asset.objects.filter(pk=retired.pk).update(status='retired')
        inactive = self.draft('DRAFT-SN-I')
        Asset.objects.filter(pk=inactive.pk).update(is_active=False)
        pending = self.draft('DRAFT-SN-P')
        self.assertEqual(selectors.pending_review_count(self.admin_user), 1)
        listed = list(selectors.asset_list_for_user(self.admin_user, needs_review=True))
        self.assertEqual([asset.pk for asset in listed], [pending.pk])

    def test_pending_review_count_and_capture_page_link(self):
        self.draft('DRAFT-SN-1')
        self.draft('DRAFT-SN-2')
        self.regular_asset()
        self.assertEqual(selectors.pending_review_count(self.admin_user), 2)
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:capture_device_list'))
        self.assertContains(response, '2 drafts pending review')
        self.assertContains(response, reverse('assets:asset_list') + '?review=pending')

class AssetUniformVehicleServiceTests(TestCase):
    def setUp(self):
        reset_seeded_catalogs()
        self.location = Locations.objects.create(LocationID=9301, name='Uniform Main')
        self.warehouse = Warehouse.objects.create(
            code='uniform-central',
            name='Uniform Central',
            warehouse_type='central',
            is_central=True,
        )
        self.uniform_category = AssetCategory.objects.create(
            code='uniform-ola3',
            name='Uniform Ola 3',
            kind='uniform',
            requires_serial=False,
            requires_inventory_number=False,
        )
        self.vehicle_category = AssetCategory.objects.create(
            code='vehicle-ola3',
            name='Vehicle Ola 3',
            kind='vehicle',
            requires_serial=False,
            requires_inventory_number=False,
        )
        self.admin_user = User.objects.create_user(username='ola3-admin', password='test')
        self.admin = Employee.objects.create(
            employeeID=9301,
            first_name='Ola',
            last_name='Admin',
            Location=self.location,
            user=self.admin_user,
            is_admin=True,
        )
        self.employee = Employee.objects.create(
            employeeID=9302,
            first_name='Ola',
            last_name='Employee',
            Location=self.location,
            is_active=True,
        )

    def uniform_data(self, **overrides):
        data = {
            'category': self.uniform_category,
            'current_warehouse': self.warehouse,
            'name': 'Uniform Shirt',
            'uniform_code': 'UF-OLA3-001',
            'garment_type': 'Shirt',
            'size': 'M',
            'lot_code': 'LOT-OLA3-1',
        }
        data.update(overrides)
        return data

    def vehicle_data(self, **overrides):
        data = {
            'category': self.vehicle_category,
            'current_warehouse': self.warehouse,
            'name': 'Ola Vehicle',
            'license_plate': 'OLA3-001',
            'vin': 'VIN-OLA3-001',
            'mileage': 100,
            'soat_expiry': date.today() + timedelta(days=10),
        }
        data.update(overrides)
        return data

    def test_create_uniform_unit_creates_detail_version_and_audit(self):
        asset = services.create_uniform_unit(self.admin_user, self.uniform_data())
        self.assertEqual(asset.uniform_detail.uniform_code, 'UF-OLA3-001')
        self.assertEqual(asset.uniform_detail.garment_type, 'Shirt')
        self.assertEqual(asset.status, 'available')
        self.assertTrue(asset.versions.filter(version_number=1).exists())
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='asset',
                entity_id=str(asset.pk),
                action='create',
            ).exists()
        )

    def test_replace_uniform_closes_old_and_links_new_unit(self):
        old_asset = services.create_uniform_unit(self.admin_user, self.uniform_data())
        new_asset = services.create_uniform_unit(
            self.admin_user,
            self.uniform_data(uniform_code='UF-OLA3-002', size='L'),
        )
        old_detail = old_asset.uniform_detail
        assignment = services.assign_asset(
            self.admin_user,
            old_asset,
            self.employee,
            location=self.location,
        )
        new_assignment = services.replace_uniform(
            self.admin_user,
            assignment,
            new_asset,
            'Worn out',
        )
        assignment.refresh_from_db()
        old_asset.refresh_from_db()
        new_asset.refresh_from_db()
        new_asset.uniform_detail.refresh_from_db()
        self.assertIsNotNone(assignment.returned_at)
        self.assertEqual(old_asset.status, 'available')
        self.assertEqual(new_asset.status, 'assigned')
        self.assertEqual(new_asset.uniform_detail.replaces_uniform_id, old_detail.pk)
        self.assertEqual(new_assignment.employee_id, self.employee.pk)
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='asset',
                entity_id=str(new_asset.pk),
                action='replacement',
            ).exists()
        )

    def test_create_vehicle_creates_detail_version_and_alerts(self):
        asset = services.create_vehicle(self.admin_user, self.vehicle_data())
        self.assertEqual(asset.vehicle_detail.license_plate, 'OLA3-001')
        self.assertEqual(asset.vehicle_detail.vin, 'VIN-OLA3-001')
        alerts = selectors.vehicle_document_alerts(asset.vehicle_detail)
        self.assertTrue(any(alert['label'] == 'SOAT' and alert['state'] == 'due' for alert in alerts))
        self.assertTrue(asset.versions.filter(version_number=1).exists())

    def test_update_vehicle_tracks_mileage_and_rejects_lower_value(self):
        asset = services.create_vehicle(self.admin_user, self.vehicle_data())
        detail, changed = services.update_vehicle(
            self.admin_user,
            asset,
            {'mileage': 150, 'soat_expiry': date.today() + timedelta(days=60)},
        )
        self.assertEqual(detail.mileage, 150)
        self.assertIn('mileage', changed)
        self.assertEqual(asset.versions.count(), 2)
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='asset',
                entity_id=str(asset.pk),
                action='update',
            ).exists()
        )
        with self.assertRaises(services.AssetValidationError):
            services.update_vehicle(self.admin_user, asset, {'mileage': 120})

    def test_assign_and_return_vehicle_tracks_mileage(self):
        asset = services.create_vehicle(self.admin_user, self.vehicle_data())
        assignment = services.assign_vehicle(
            self.admin_user,
            asset,
            self.employee,
            self.location,
            initial_mileage=150,
        )
        asset.refresh_from_db()
        self.assertEqual(asset.status, 'assigned')
        self.assertEqual(VehicleDetail.objects.get(asset=asset).mileage, 150)
        services.return_vehicle(
            self.admin_user,
            assignment,
            'End of trip',
            200,
            final_status='available',
        )
        assignment.refresh_from_db()
        asset.refresh_from_db()
        self.assertIsNotNone(assignment.returned_at)
        self.assertEqual(asset.status, 'available')
        self.assertEqual(VehicleDetail.objects.get(asset=asset).mileage, 200)

    def test_vehicle_cannot_receive_lower_initial_or_final_mileage(self):
        asset = services.create_vehicle(self.admin_user, self.vehicle_data())
        with self.assertRaises(services.AssetValidationError):
            services.assign_vehicle(
                self.admin_user,
                asset,
                self.employee,
                self.location,
                initial_mileage=50,
            )
        assignment = services.assign_vehicle(
            self.admin_user,
            asset,
            self.employee,
            self.location,
            initial_mileage=150,
        )
        with self.assertRaises(services.AssetValidationError):
            services.return_vehicle(
                self.admin_user,
                assignment,
                'End',
                120,
            )


class AssetUniformVehicleViewTests(TestCase):
    def setUp(self):
        reset_seeded_catalogs()
        self.location = Locations.objects.create(LocationID=9401, name='Special View')
        self.warehouse = Warehouse.objects.create(
            code='special-view-central',
            name='Special View Central',
            warehouse_type='central',
            is_central=True,
        )
        self.uniform_category = AssetCategory.objects.create(
            code='uniform-view',
            name='Uniform View',
            kind='uniform',
            requires_serial=False,
            requires_inventory_number=False,
        )
        self.vehicle_category = AssetCategory.objects.create(
            code='vehicle-view',
            name='Vehicle View',
            kind='vehicle',
            requires_serial=False,
            requires_inventory_number=False,
        )
        self.admin_user = User.objects.create_user(username='special-view-admin', password='test')
        self.admin = Employee.objects.create(
            employeeID=9401,
            first_name='Special',
            last_name='Admin',
            Location=self.location,
            user=self.admin_user,
            is_admin=True,
        )
        self.plain_user = User.objects.create_user(username='special-view-user', password='test')
        self.plain_employee = Employee.objects.create(
            employeeID=9402,
            first_name='Special',
            last_name='User',
            Location=self.location,
            user=self.plain_user,
            is_active=True,
        )

    def uniform_post_data(self, **overrides):
        data = {
            'category': self.uniform_category.pk,
            'current_warehouse': self.warehouse.pk,
            'name': 'View Uniform',
            'uniform_code': 'UF-VIEW-001',
            'garment_type': 'Shirt',
            'size': 'M',
            'lot_code': 'LOT-VIEW-1',
        }
        data.update(overrides)
        return data

    def vehicle_post_data(self, **overrides):
        data = {
            'category': self.vehicle_category.pk,
            'current_warehouse': self.warehouse.pk,
            'name': 'View Vehicle',
            'license_plate': 'VIEW-001',
            'vin': 'VIN-VIEW-001',
            'mileage': 100,
            'soat_expiry': (date.today() + timedelta(days=10)).isoformat(),
        }
        data.update(overrides)
        return data

    def test_uniform_list_create_and_detail_render(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse('assets:uniform_create'), self.uniform_post_data())
        self.assertEqual(response.status_code, 302)
        asset = Asset.objects.get(uniform_detail__uniform_code='UF-VIEW-001')
        list_response = self.client.get(reverse('assets:uniform_list'))
        self.assertContains(list_response, 'UF-VIEW-001')
        detail_response = self.client.get(reverse('assets:asset_detail', args=[asset.pk]))
        self.assertContains(detail_response, 'Uniform unit')
        self.assertContains(detail_response, 'LOT-VIEW-1')

    def test_uniform_replace_view(self):
        old_asset = services.create_uniform_unit(
            self.admin_user,
            self.uniform_post_data() | {
                'category': self.uniform_category,
                'current_warehouse': self.warehouse,
            },
        )
        new_asset = services.create_uniform_unit(
            self.admin_user,
            self.uniform_post_data(uniform_code='UF-VIEW-002', size='L') | {
                'category': self.uniform_category,
                'current_warehouse': self.warehouse,
            },
        )
        assignment = services.assign_asset(
            self.admin_user,
            old_asset,
            self.plain_employee,
            location=self.location,
        )
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:uniform_replace', args=[assignment.pk]),
            {'new_uniform': new_asset.pk, 'reason': 'Worn out'},
        )
        self.assertEqual(response.status_code, 302)
        assignment.refresh_from_db()
        self.assertIsNotNone(assignment.returned_at)
        new_asset.uniform_detail.refresh_from_db()
        self.assertEqual(new_asset.uniform_detail.replaces_uniform_id, old_asset.uniform_detail.pk)

    def test_vehicle_create_list_detail_sheet_assign_and_return(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse('assets:vehicle_create'), self.vehicle_post_data())
        self.assertEqual(response.status_code, 302)
        asset = Asset.objects.get(vehicle_detail__license_plate='VIEW-001')
        list_response = self.client.get(reverse('assets:vehicle_list'))
        self.assertContains(list_response, 'VIEW-001')
        detail_response = self.client.get(reverse('assets:asset_detail', args=[asset.pk]))
        self.assertContains(detail_response, 'Vehicle sheet')
        sheet_response = self.client.post(
            reverse('assets:vehicle_update', args=[asset.pk]),
            {
                'license_plate': 'VIEW-001',
                'vin': 'VIN-VIEW-001',
                'mileage': 175,
                'soat_expiry': (date.today() + timedelta(days=60)).isoformat(),
            },
        )
        self.assertEqual(sheet_response.status_code, 302)
        self.assertEqual(VehicleDetail.objects.get(asset=asset).mileage, 175)
        assigned_at = timezone.localtime().strftime('%Y-%m-%dT%H:%M')
        assign_response = self.client.post(
            reverse('assets:vehicle_assign', args=[asset.pk]),
            {
                'employee': self.plain_employee.pk,
                'location': self.location.pk,
                'assigned_at': assigned_at,
                'initial_mileage': 200,
            },
        )
        self.assertEqual(assign_response.status_code, 302)
        assignment = AssetAssignment.objects.get(asset=asset, returned_at__isnull=True)
        self.assertEqual(VehicleDetail.objects.get(asset=asset).mileage, 200)
        return_response = self.client.post(
            reverse('assets:vehicle_return', args=[assignment.pk]),
            {
                'reason': 'Trip completed',
                'returned_at': assigned_at,
                'final_status': 'available',
                'final_mileage': 250,
            },
        )
        self.assertEqual(return_response.status_code, 302)
        assignment.refresh_from_db()
        self.assertIsNotNone(assignment.returned_at)
        self.assertEqual(VehicleDetail.objects.get(asset=asset).mileage, 250)

    def test_specialized_create_forbidden_for_plain_user(self):
        self.client.force_login(self.plain_user)
        uniform_response = self.client.post(
            reverse('assets:uniform_create'),
            self.uniform_post_data(),
        )
        vehicle_response = self.client.post(
            reverse('assets:vehicle_create'),
            self.vehicle_post_data(),
        )
        self.assertEqual(uniform_response.status_code, 403)
        self.assertEqual(vehicle_response.status_code, 403)


class AssetConsumableServiceTests(TestCase):
    def setUp(self):
        reset_seeded_catalogs()
        self.location = Locations.objects.create(LocationID=9501, name='Consumable Main')
        self.other_location = Locations.objects.create(LocationID=9502, name='Consumable Other')
        self.warehouse = Warehouse.objects.create(
            code='consumable-central',
            name='Consumable Central',
            warehouse_type='central',
            is_central=True,
        )
        self.project = workOrder.objects.create(
            prismID='PR-9501',
            workOrderId='WO-9501',
            PO='PO-9501',
            Location=self.location,
        )
        self.other_project = workOrder.objects.create(
            prismID='PR-9502',
            workOrderId='WO-9502',
            PO='PO-9502',
            Location=self.other_location,
        )
        self.admin_user = User.objects.create_user(username='consumable-admin', password='test')
        self.admin = Employee.objects.create(
            employeeID=9501,
            first_name='Consumable',
            last_name='Admin',
            Location=self.location,
            user=self.admin_user,
            is_admin=True,
        )
        self.cost_admin_user = User.objects.create_user(
            username='consumable-cost-admin',
            password='test',
        )
        self.cost_admin = Employee.objects.create(
            employeeID=9502,
            first_name='Consumable',
            last_name='Cost Admin',
            Location=self.location,
            user=self.cost_admin_user,
            is_admin=True,
            is_asset_cost_manager=True,
        )
        self.manager_user = User.objects.create_user(username='consumable-manager', password='test')
        self.manager = Employee.objects.create(
            employeeID=9503,
            first_name='Consumable',
            last_name='Manager',
            Location=self.location,
            user=self.manager_user,
            is_manager=True,
        )
        self.supervisor_user = User.objects.create_user(
            username='consumable-supervisor',
            password='test',
        )
        self.supervisor = Employee.objects.create(
            employeeID=9504,
            first_name='Consumable',
            last_name='Supervisor',
            Location=self.location,
            user=self.supervisor_user,
            is_supervisor=True,
        )
        self.employee = Employee.objects.create(
            employeeID=9505,
            first_name='Consumable',
            last_name='Employee',
            Location=self.location,
            is_active=True,
        )
        self.provider = services.create_provider(
            self.admin_user,
            {'code': 'PROV-9501', 'name': 'Provider 9501', 'is_active': True},
        )
        self.provider_two = services.create_provider(
            self.admin_user,
            {'code': 'PROV-9502', 'name': 'Provider 9502', 'is_active': True},
        )
        self.material = services.create_consumable_material(
            self.admin_user,
            {
                'code': 'MAT-9501',
                'name': 'Cable 9501',
                'unit_of_measure': 'm',
                'ownership': 'company',
                'minimum_stock': Decimal('10'),
                'is_active': True,
            },
        )

    def receipt_data(self, **overrides):
        data = {
            'material': self.material,
            'provider': self.provider,
            'warehouse': self.warehouse,
            'project': self.project,
            'lot_code': 'LOT-9501',
            'quantity': Decimal('100'),
            'received_date': date.today(),
        }
        data.update(overrides)
        return data

    def receive(self, **overrides):
        return services.receive_consumable(self.admin_user, self.receipt_data(**overrides))

    def test_receive_creates_lot_movement_and_audit(self):
        lot = self.receive()
        self.assertEqual(lot.quantity_received, Decimal('100'))
        self.assertEqual(lot.quantity_on_hand, Decimal('100'))
        self.assertTrue(
            lot.movements.filter(movement_type='receipt', quantity=Decimal('100')).exists()
        )
        self.assertTrue(
            AssetAuditLog.objects.filter(
                entity_type='consumable',
                entity_id=str(lot.pk),
                action='create',
            ).exists()
        )

    def test_receipt_accumulates_existing_lot(self):
        self.receive()
        lot = self.receive(quantity=Decimal('50'))
        self.assertEqual(ConsumableLot.objects.count(), 1)
        self.assertEqual(lot.quantity_received, Decimal('150'))
        self.assertEqual(lot.quantity_on_hand, Decimal('150'))
        self.assertEqual(lot.movements.count(), 2)

    def test_same_material_can_have_multiple_providers(self):
        self.receive()
        self.receive(provider=self.provider_two)
        self.assertEqual(ConsumableLot.objects.filter(material=self.material).count(), 2)

    def test_consumption_never_goes_negative(self):
        lot = self.receive()
        movement = services.consume_consumable(
            self.admin_user,
            lot,
            Decimal('30'),
            self.project,
            self.employee,
        )
        lot.refresh_from_db()
        self.assertEqual(lot.quantity_on_hand, Decimal('70'))
        self.assertEqual(movement.movement_type, 'consumption')
        with self.assertRaises(services.AssetValidationError):
            services.consume_consumable(
                self.admin_user,
                lot,
                Decimal('100'),
                self.project,
                self.employee,
            )
        lot.refresh_from_db()
        self.assertEqual(lot.quantity_on_hand, Decimal('70'))

    def test_return_cannot_exceed_consumed_quantity(self):
        lot = self.receive()
        services.consume_consumable(self.admin_user, lot, Decimal('10'), self.project, self.employee)
        with self.assertRaises(services.AssetValidationError):
            services.return_consumable(self.admin_user, lot, Decimal('11'), self.project, self.employee)
        lot.refresh_from_db()
        self.assertEqual(lot.quantity_on_hand, Decimal('90'))
        self.assertFalse(lot.movements.filter(movement_type='return').exists())

    def test_return_cap_counts_previous_returns(self):
        lot = self.receive()
        services.consume_consumable(self.admin_user, lot, Decimal('10'), self.project, self.employee)
        services.return_consumable(self.admin_user, lot, Decimal('6'), self.project, self.employee)
        services.return_consumable(self.admin_user, lot, Decimal('4'), self.project, self.employee)
        with self.assertRaises(services.AssetValidationError):
            services.return_consumable(self.admin_user, lot, Decimal('1'), self.project, self.employee)
        lot.refresh_from_db()
        self.assertEqual(lot.quantity_on_hand, Decimal('100'))

    def test_return_without_consumption_is_rejected(self):
        lot = self.receive()
        with self.assertRaises(services.AssetValidationError):
            services.return_consumable(self.admin_user, lot, Decimal('1'), self.project, self.employee)
        lot.refresh_from_db()
        self.assertEqual(lot.quantity_on_hand, Decimal('100'))

    def test_return_cap_is_per_project(self):
        lot = self.receive(project=None, lot_code='LOT-9501-OPEN')
        services.consume_consumable(self.admin_user, lot, Decimal('10'), self.project, self.employee)
        with self.assertRaises(services.AssetValidationError):
            services.return_consumable(
                self.admin_user, lot, Decimal('1'), self.other_project, self.employee
            )
        services.return_consumable(self.admin_user, lot, Decimal('10'), self.project, self.employee)
        lot.refresh_from_db()
        self.assertEqual(lot.quantity_on_hand, Decimal('100'))

    def test_return_and_adjustment_update_stock(self):
        lot = self.receive()
        services.consume_consumable(
            self.admin_user,
            lot,
            Decimal('30'),
            self.project,
            self.employee,
        )
        services.return_consumable(
            self.admin_user,
            lot,
            Decimal('10'),
            employee=self.employee,
        )
        services.adjust_consumable(
            self.admin_user,
            lot,
            Decimal('5'),
            'decrease',
            'Damaged units',
        )
        services.adjust_consumable(
            self.admin_user,
            lot,
            Decimal('5'),
            'increase',
            'Recount',
        )
        lot.refresh_from_db()
        self.assertEqual(lot.quantity_on_hand, Decimal('80'))
        self.assertEqual(lot.movements.count(), 5)
        self.assertEqual(lot.movements.filter(direction='increase').count(), 3)
        self.assertEqual(lot.movements.filter(direction='decrease').count(), 2)
        with self.assertRaises(services.AssetValidationError):
            services.adjust_consumable(
                self.admin_user,
                lot,
                Decimal('1000'),
                'decrease',
                'Invalid',
            )

    def test_manager_is_scoped_to_project_location(self):
        lot = services.receive_consumable(
            self.manager_user,
            self.receipt_data(quantity=Decimal('20')),
        )
        self.assertEqual(lot.quantity_on_hand, Decimal('20'))
        with self.assertRaises(services.AssetPermissionDenied):
            services.receive_consumable(
                self.manager_user,
                self.receipt_data(
                    project=self.other_project,
                    lot_code='LOT-OTHER',
                    quantity=Decimal('5'),
                ),
            )
        other_lot = self.receive(
            project=self.other_project,
            lot_code='LOT-OTHER-2',
            quantity=Decimal('5'),
        )
        self.assertFalse(
            selectors.consumable_lot_list_for_user(self.manager_user)
            .filter(pk=other_lot.pk)
            .exists()
        )

    def test_supervisor_cannot_operate_consumables(self):
        with self.assertRaises(services.AssetPermissionDenied):
            services.receive_consumable(
                self.supervisor_user,
                self.receipt_data(),
            )

    def test_consumable_cost_requires_cost_permission(self):
        with self.assertRaises(services.AssetPermissionDenied):
            services.receive_consumable(
                self.admin_user,
                self.receipt_data(unit_cost=Decimal('2.00')),
            )
        self.assertFalse(ConsumableLot.objects.exists())
        self.assertTrue(
            AssetAuditLog.objects.filter(entity_type='cost', action='denied').exists()
        )
        lot = services.receive_consumable(
            self.cost_admin_user,
            self.receipt_data(unit_cost=Decimal('2.00')),
        )
        self.assertEqual(lot.unit_cost, Decimal('2.00'))

    def test_low_stock_selector(self):
        self.receive(quantity=Decimal('5'))
        self.assertTrue(
            selectors.low_stock_consumable_lots(self.admin_user)
            .filter(material=self.material)
            .exists()
        )

    def test_provider_and_material_catalog_are_unique(self):
        with self.assertRaises(services.AssetValidationError):
            services.create_provider(
                self.admin_user,
                {'code': 'PROV-9501', 'name': 'Duplicate'},
            )
        with self.assertRaises(services.AssetValidationError):
            services.create_consumable_material(
                self.admin_user,
                {
                    'code': 'MAT-9501',
                    'name': 'Duplicate',
                    'unit_of_measure': 'm',
                },
            )


class AssetConsumableViewTests(TestCase):
    def setUp(self):
        reset_seeded_catalogs()
        self.location = Locations.objects.create(LocationID=9601, name='Consumable View Main')
        self.other_location = Locations.objects.create(LocationID=9602, name='Consumable View Other')
        self.warehouse = Warehouse.objects.create(
            code='consumable-view-central',
            name='Consumable View Central',
            warehouse_type='central',
            is_central=True,
        )
        self.project = workOrder.objects.create(
            prismID='PR-9601',
            workOrderId='WO-9601',
            PO='PO-9601',
            Location=self.location,
        )
        self.other_project = workOrder.objects.create(
            prismID='PR-9602',
            workOrderId='WO-9602',
            PO='PO-9602',
            Location=self.other_location,
        )
        self.admin_user = User.objects.create_user(username='consumable-view-admin', password='test')
        self.admin = Employee.objects.create(
            employeeID=9601,
            first_name='Consumable',
            last_name='View Admin',
            Location=self.location,
            user=self.admin_user,
            is_admin=True,
        )
        self.manager_user = User.objects.create_user(
            username='consumable-view-manager',
            password='test',
        )
        self.manager = Employee.objects.create(
            employeeID=9602,
            first_name='Consumable',
            last_name='View Manager',
            Location=self.location,
            user=self.manager_user,
            is_manager=True,
        )
        self.plain_user = User.objects.create_user(username='consumable-view-plain', password='test')
        self.plain_employee = Employee.objects.create(
            employeeID=9603,
            first_name='Consumable',
            last_name='View Plain',
            Location=self.location,
            user=self.plain_user,
            is_active=True,
        )
        self.employee = Employee.objects.create(
            employeeID=9604,
            first_name='Consumable',
            last_name='Responsible',
            Location=self.location,
            is_active=True,
        )
        self.provider = services.create_provider(
            self.admin_user,
            {'code': 'PROV-9601', 'name': 'View Provider', 'is_active': True},
        )
        self.material = services.create_consumable_material(
            self.admin_user,
            {
                'code': 'MAT-9601',
                'name': 'View Cable',
                'unit_of_measure': 'm',
                'ownership': 'company',
                'minimum_stock': Decimal('10'),
                'is_active': True,
            },
        )
        self.lot = services.receive_consumable(
            self.admin_user,
            {
                'material': self.material,
                'provider': self.provider,
                'warehouse': self.warehouse,
                'project': self.project,
                'lot_code': 'LOT-9601',
                'quantity': Decimal('100'),
                'received_date': date.today(),
            },
        )
        self.other_lot = services.receive_consumable(
            self.admin_user,
            {
                'material': self.material,
                'provider': self.provider,
                'warehouse': self.warehouse,
                'project': self.other_project,
                'lot_code': 'LOT-9602',
                'quantity': Decimal('20'),
                'received_date': date.today(),
            },
        )

    def test_consumable_list_detail_and_report_render(self):
        self.client.force_login(self.admin_user)
        list_response = self.client.get(reverse('assets:consumable_lot_list'))
        self.assertEqual(list_response.status_code, 200)
        self.assertContains(list_response, 'LOT-9601')
        detail_response = self.client.get(
            reverse('assets:consumable_lot_detail', args=[self.lot.pk]),
        )
        self.assertContains(detail_response, 'Lot information')
        report_response = self.client.get(reverse('assets:consumable_report'))
        self.assertEqual(report_response.status_code, 200)
        self.assertContains(report_response, 'Receipt')

    def test_receive_form_does_not_render_every_work_order(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:consumable_receive'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'WO-9601')
        self.assertNotContains(response, 'WO-9602')
        self.assertContains(response, reverse('assets:consumable_project_search'))
        invalid = self.client.post(reverse('assets:consumable_receive'), {'project': self.project.pk})
        self.assertContains(invalid, f'<option value="{self.project.pk}" selected>WO-9601')

    def test_project_search_matches_scopes_and_limits_results(self):
        url = reverse('assets:consumable_project_search')
        for index in range(25):
            workOrder.objects.create(
                prismID=f'PR-SRCH-{index}',
                workOrderId=f'WO-SRCH-{index:02d}',
                PO='PO-SRCH',
                Location=self.location,
            )
        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.get(url, {'q': 'W'}).json()['results'], [])
        found = self.client.get(url, {'q': '9602'}).json()['results']
        self.assertEqual([item['id'] for item in found], [self.other_project.pk])
        self.assertIn('WO-9602', found[0]['label'])
        self.assertEqual(len(self.client.get(url, {'q': 'srch'}).json()['results']), 20)
        self.client.force_login(self.manager_user)
        self.assertEqual(self.client.get(url, {'q': '9602'}).json()['results'], [])
        self.assertEqual(len(self.client.get(url, {'q': '9601'}).json()['results']), 1)
        self.client.force_login(self.plain_user)
        self.assertEqual(self.client.get(url, {'q': '9601'}).status_code, 403)

    def test_manager_cannot_receive_into_project_outside_location(self):
        self.client.force_login(self.manager_user)
        response = self.client.post(
            reverse('assets:consumable_receive'),
            {
                'material': self.material.pk,
                'provider': self.provider.pk,
                'warehouse': self.warehouse.pk,
                'project': self.other_project.pk,
                'lot_code': 'LOT-OUTSIDE',
                'quantity': '5',
                'received_date': date.today().isoformat(),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(ConsumableLot.objects.filter(lot_code='LOT-OUTSIDE').exists())

    def test_receipt_consume_return_adjust_views(self):
        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.get(reverse('assets:consumable_receive')).status_code, 200)
        response = self.client.post(
            reverse('assets:consumable_receive'),
            {
                'material': self.material.pk,
                'provider': self.provider.pk,
                'warehouse': self.warehouse.pk,
                'project': self.project.pk,
                'lot_code': 'LOT-VIEW-2',
                'quantity': '50',
                'received_date': date.today().isoformat(),
            },
        )
        self.assertEqual(response.status_code, 302)
        lot = ConsumableLot.objects.get(lot_code='LOT-VIEW-2')
        for url_name in ('consumable_consume', 'consumable_return', 'consumable_adjust'):
            self.assertEqual(self.client.get(reverse(f'assets:{url_name}', args=[lot.pk])).status_code, 200)
        consume_response = self.client.post(
            reverse('assets:consumable_consume', args=[lot.pk]),
            {
                'project': self.project.pk,
                'employee': self.employee.pk,
                'quantity': '10',
                'movement_date': date.today().isoformat(),
            },
        )
        self.assertEqual(consume_response.status_code, 302)
        return_response = self.client.post(
            reverse('assets:consumable_return', args=[lot.pk]),
            {
                'project': self.project.pk,
                'employee': self.employee.pk,
                'quantity': '5',
                'movement_date': date.today().isoformat(),
            },
        )
        self.assertEqual(return_response.status_code, 302)
        adjust_response = self.client.post(
            reverse('assets:consumable_adjust', args=[lot.pk]),
            {
                'direction': 'decrease',
                'quantity': '5',
                'reason': 'Damaged',
                'movement_date': date.today().isoformat(),
            },
        )
        self.assertEqual(adjust_response.status_code, 302)
        lot.refresh_from_db()
        self.assertEqual(lot.quantity_on_hand, Decimal('40'))

    def test_operation_error_is_shown_once(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:consumable_return', args=[self.lot.pk]),
            {
                'project': self.project.pk,
                'employee': self.employee.pk,
                'quantity': '99',
                'movement_date': date.today().isoformat(),
            },
        )
        self.assertEqual(response.status_code, 200)
        message = 'There is no consumed quantity left to return from this lot for this project.'
        self.assertEqual(response.content.decode().count(message), 1)

    def create_outside_employee(self):
        return Employee.objects.create(
            employeeID=9605,
            first_name='Outside',
            last_name='Consumer',
            Location=self.other_location,
            is_active=True,
        )

    def test_manager_consume_form_lists_only_location_employees(self):
        self.create_outside_employee()
        self.client.force_login(self.manager_user)
        for name in ('assets:consumable_consume', 'assets:consumable_return'):
            response = self.client.get(reverse(name, args=[self.lot.pk]))
            self.assertContains(response, 'Consumable, Responsible')
            self.assertNotContains(response, 'Outside, Consumer')

    def test_manager_cannot_consume_for_employee_outside_location(self):
        outside = self.create_outside_employee()
        with self.assertRaises(services.AssetPermissionDenied):
            services.consume_consumable(self.manager_user, self.lot, '1', self.project, outside)
        with self.assertRaises(services.AssetPermissionDenied):
            services.return_consumable(self.manager_user, self.lot, '1', self.project, outside)
        self.assertEqual(
            AssetAuditLog.objects.filter(entity_type='consumable', action='denied').count(),
            2,
        )

    def test_admin_can_consume_for_employee_outside_location(self):
        outside = self.create_outside_employee()
        movement = services.consume_consumable(self.admin_user, self.lot, '1', self.project, outside)
        self.assertEqual(movement.employee, outside)

    def test_provider_update_view_records_before_values(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:provider_update', args=[self.provider.pk]),
            {'code': self.provider.code, 'name': 'View Provider Renamed', 'is_active': 'on'},
        )
        self.assertEqual(response.status_code, 302)
        audit = AssetAuditLog.objects.filter(
            entity_type='provider',
            entity_id=str(self.provider.pk),
            action='update',
        ).latest('created_at')
        self.assertEqual(audit.before['name'], 'View Provider')
        self.assertEqual(audit.after['name'], 'View Provider Renamed')

    def test_material_update_view_records_before_values(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('assets:consumable_material_update', args=[self.material.pk]),
            {
                'code': self.material.code,
                'name': 'View Cable Renamed',
                'description': '',
                'unit_of_measure': self.material.unit_of_measure,
                'ownership': self.material.ownership,
                'minimum_stock': '10',
                'is_active': 'on',
            },
        )
        self.assertEqual(response.status_code, 302)
        audit = AssetAuditLog.objects.filter(
            entity_type='consumable',
            entity_id=str(self.material.pk),
            action='update',
        ).latest('created_at')
        self.assertEqual(audit.before['name'], 'View Cable')
        self.assertEqual(audit.after['name'], 'View Cable Renamed')

    def test_provider_and_material_catalog_views(self):
        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.get(reverse('assets:provider_list')).status_code, 200)
        self.assertEqual(self.client.get(reverse('assets:provider_create')).status_code, 200)
        self.assertEqual(self.client.get(reverse('assets:provider_update', args=[self.provider.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse('assets:consumable_material_list')).status_code, 200)
        self.assertEqual(self.client.get(reverse('assets:consumable_material_create')).status_code, 200)
        self.assertEqual(self.client.get(reverse('assets:consumable_material_update', args=[self.material.pk])).status_code, 200)
        response = self.client.post(
            reverse('assets:provider_create'),
            {'code': 'PROV-VIEW-2', 'name': 'New View Provider', 'is_active': 'on'},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Provider.objects.filter(code='PROV-VIEW-2').exists())
        response = self.client.post(
            reverse('assets:consumable_material_create'),
            {
                'code': 'MAT-VIEW-2',
                'name': 'New View Material',
                'unit_of_measure': 'unit',
                'ownership': 'company',
                'minimum_stock': '5',
                'is_active': 'on',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(ConsumableMaterial.objects.filter(code='MAT-VIEW-2').exists())

    def test_exports_work_and_hide_cost(self):
        self.client.force_login(self.admin_user)
        stock_response = self.client.get(reverse('assets:consumable_lot_export'))
        self.assertEqual(stock_response.status_code, 200)
        self.assertNotIn('Unit cost', stock_response.content.decode())
        excel_response = self.client.get(reverse('assets:consumable_lot_export_excel'))
        self.assertEqual(excel_response.status_code, 200)
        self.assertEqual(excel_response['Content-Type'], 'application/vnd.ms-excel')
        self.assertTrue(excel_response.content.startswith(b'\xd0\xcf\x11\xe0'))
        pdf_response = self.client.get(reverse('assets:consumable_lot_export_pdf'))
        self.assertEqual(pdf_response.status_code, 200)
        self.assertEqual(pdf_response['Content-Type'], 'application/pdf')
        self.assertTrue(pdf_response.content.startswith(b'%PDF'))
        report_response = self.client.get(reverse('assets:consumable_report_export'))
        self.assertEqual(report_response.status_code, 200)
        self.assertIn('Receipt', report_response.content.decode())
        movement_excel = self.client.get(
            reverse('assets:consumable_report_export_excel'),
        )
        self.assertEqual(movement_excel.status_code, 200)
        self.assertTrue(movement_excel.content.startswith(b'\xd0\xcf\x11\xe0'))
        movement_pdf = self.client.get(reverse('assets:consumable_report_export_pdf'))
        self.assertEqual(movement_pdf.status_code, 200)
        self.assertTrue(movement_pdf.content.startswith(b'%PDF'))

    def test_manager_scope_and_plain_user_forbidden(self):
        self.client.force_login(self.manager_user)
        list_response = self.client.get(reverse('assets:consumable_lot_list'))
        self.assertContains(list_response, 'LOT-9601')
        self.assertNotContains(list_response, 'LOT-9602')
        other_response = self.client.get(
            reverse('assets:consumable_lot_detail', args=[self.other_lot.pk]),
        )
        self.assertEqual(other_response.status_code, 403)
        self.client.force_login(self.plain_user)
        self.assertEqual(
            self.client.get(reverse('assets:consumable_lot_list')).status_code,
            403,
        )

    def test_reconciliation_reports_mismatches(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:consumable_reconciliation'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'All visible lots reconcile')
        self.lot.quantity_on_hand += Decimal('5')
        self.lot.save(update_fields=('quantity_on_hand',))
        response = self.client.get(reverse('assets:consumable_reconciliation'))
        self.assertContains(response, 'Mismatch')
        self.assertContains(response, '5.00')
        filtered = self.client.get(
            reverse('assets:consumable_reconciliation'),
            {'mismatch': '1'},
        )
        self.assertContains(filtered, 'LOT-9601')
        self.assertNotContains(filtered, 'LOT-9602')

    def test_project_filters_only_list_projects_with_consumables(self):
        unused = workOrder.objects.create(
            prismID='PR-9699',
            workOrderId='WO-9699-UNUSED',
            PO='PO-9699',
            Location=self.location,
        )
        ConsumableLot.objects.create(
            material=self.material,
            lot_code='FILTER-LOT-1',
            warehouse=self.warehouse,
            provider=self.provider,
            project=self.project,
            quantity_received=Decimal('1'),
            quantity_on_hand=Decimal('1'),
            received_date=date.today(),
        )
        self.client.force_login(self.admin_user)
        for name in ('consumable_lot_list', 'consumable_reconciliation', 'consumable_report'):
            response = self.client.get(reverse(f'assets:{name}'))
            projects = list(response.context['projects'])
            self.assertIn(self.project, projects, name)
            self.assertNotIn(unused, projects, name)
            self.assertNotContains(response, 'WO-9699-UNUSED')

    def test_consumable_lists_are_paginated(self):
        for index in range(30):
            ConsumableLot.objects.create(
                material=self.material,
                lot_code=f'PAGE-{index:02d}',
                warehouse=self.warehouse,
                provider=self.provider,
                project=self.project,
                quantity_received=Decimal('1'),
                quantity_on_hand=Decimal('1'),
                received_date=date.today(),
            )
        self.client.force_login(self.admin_user)
        first_page = self.client.get(reverse('assets:consumable_lot_list'))
        self.assertEqual(first_page.status_code, 200)
        self.assertEqual(len(first_page.context['lots']), 10)
        last_page = self.client.get(
            reverse('assets:consumable_lot_list'),
            {'page': '4'},
        )
        self.assertEqual(last_page.status_code, 200)
        self.assertEqual(len(last_page.context['lots']), 2)

    def test_catalog_lists_are_paginated(self):
        Provider.objects.bulk_create(
            [
                Provider(code=f'PAGE-PROV-{index:02d}', name=f'Paged Provider {index:02d}')
                for index in range(30)
            ]
        )
        ConsumableMaterial.objects.bulk_create(
            [
                ConsumableMaterial(
                    code=f'PAGE-MAT-{index:02d}',
                    name=f'Paged Material {index:02d}',
                    unit_of_measure='unit',
                )
                for index in range(30)
            ]
        )
        self.client.force_login(self.admin_user)
        provider_first = self.client.get(reverse('assets:provider_list'))
        self.assertEqual(len(provider_first.context['providers']), 10)
        provider_last = self.client.get(
            reverse('assets:provider_list'),
            {'page': '4'},
        )
        self.assertEqual(len(provider_last.context['providers']), 1)
        material_first = self.client.get(reverse('assets:consumable_material_list'))
        self.assertEqual(len(material_first.context['materials']), 10)
        material_last = self.client.get(
            reverse('assets:consumable_material_list'),
            {'page': '4'},
        )
        self.assertEqual(len(material_last.context['materials']), 1)
