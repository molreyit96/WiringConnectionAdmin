from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from assets import permissions, services
from assets.models import (
    Asset,
    AssetAssignment,
    AssetAuditLog,
    AssetCategory,
    AssetVersion,
    CaptureDevice,
    ConsumableLot,
    ConsumableMaterial,
    ConsumableMovement,
    Provider,
    UniformDetail,
    Warehouse,
    WarehouseMovement,
)
from workOrder.models import Employee, Locations


class AssetModelConstraintTests(TestCase):
    def setUp(self):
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
        services.set_cost_manager(self.admin_user, self.cost_target, True)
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
            services.set_cost_manager(self.admin_user, self.employee, True)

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

    def test_dashboard_renders_for_admin(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Asset Inventory')

    def test_asset_list_and_detail_render(self):
        asset = self.create_asset()
        self.client.force_login(self.admin_user)
        list_response = self.client.get(reverse('assets:asset_list'))
        self.assertEqual(list_response.status_code, 200)
        self.assertContains(list_response, asset.name)
        detail_response = self.client.get(reverse('assets:asset_detail', args=[asset.pk]))
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, asset.name)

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
