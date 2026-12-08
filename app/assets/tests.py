from datetime import date

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from assets.models import (
    Asset,
    AssetAssignment,
    AssetCategory,
    CaptureDevice,
    ConsumableLot,
    ConsumableMaterial,
    ConsumableMovement,
    Provider,
    UniformDetail,
    Warehouse,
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
