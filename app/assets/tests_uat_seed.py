from datetime import timedelta
from io import StringIO
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management import call_command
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
    VehicleDetail,
)
from workOrder.models import Employee, Locations, workOrder


class SeedAssetsUatCommandTests(TestCase):
    def run_seed(self, volume_assets=0):
        stdout = StringIO()
        call_command(
            'seed_assets_uat',
            confirm=True,
            password='UatSeed123!',
            volume_assets=volume_assets,
            stdout=stdout,
        )
        return stdout.getvalue()

    def test_seed_creates_uat_data_and_is_idempotent(self):
        self.run_seed(volume_assets=5)

        self.assertTrue(Locations.objects.filter(LocationID=9001).exists())
        self.assertTrue(Locations.objects.filter(LocationID=9002).exists())
        self.assertTrue(Locations.objects.filter(LocationID=9003).exists())
        self.assertTrue(User.objects.filter(username='uat.superadmin').exists())
        self.assertTrue(User.objects.filter(username='uat.manager').exists())
        self.assertTrue(User.objects.filter(username='uat.user').exists())

        manager = Employee.objects.get(employeeID=9003)
        final_employee = Employee.objects.get(employeeID=9005)
        self.assertTrue(manager.is_manager)
        self.assertEqual(manager.Location_id, 9001)
        self.assertTrue(
            AssetAssignment.objects.filter(
                asset__inventory_number='UAT-ACT-ASSIGNED-USER',
                employee=final_employee,
                returned_at__isnull=True,
            ).exists()
        )
        self.assertTrue(
            AssetAssignment.objects.filter(
                asset__inventory_number='UAT-ACT-SOUTH',
                employee__employeeID=9004,
                returned_at__isnull=True,
            ).exists()
        )
        self.assertTrue(
            AssetAssignment.objects.filter(
                asset__inventory_number='UAT-ACT-INACTIVE-VALID',
                returned_at__isnull=True,
            ).exists()
        )
        self.assertTrue(
            AssetAssignment.objects.filter(
                asset__inventory_number='UAT-ACT-INACTIVE-INVALID',
                returned_at__isnull=True,
            ).exists()
        )

        complete = Asset.objects.get(inventory_number='UAT-ACT-LAPTOP-FULL')
        self.assertEqual(complete.computer_detail.hostname, 'UAT-LAPTOP-FULL')
        self.assertEqual(complete.computer_detail.ram_total_mb, 32768)
        incomplete = Asset.objects.get(inventory_number='UAT-ACT-LAPTOP-INCOMPLETE')
        self.assertIsNone(incomplete.computer_detail.hostname)

        self.assertEqual(Asset.objects.get(inventory_number='UAT-ACT-NO-SERIAL').serial_number, '')
        self.assertEqual(
            Asset.objects.get(inventory_number='UAT-ACT-DISCONTINUED').status,
            'discontinued',
        )
        self.assertEqual(
            Asset.objects.get(inventory_number='UAT-ACT-RETIRED').status,
            'retired',
        )
        self.assertTrue(
            Asset.objects.get(inventory_number='UAT-ACT-SECONDARY').current_warehouse.code
            == 'UAT-SECONDARY'
        )
        self.assertEqual(Asset.objects.filter(inventory_number__startswith='UAT-VOL-').count(), 5)

        vehicle = Asset.objects.get(inventory_number='UAT-VEH-001')
        self.assertTrue(VehicleDetail.objects.filter(asset=vehicle).exists())

        self.assertEqual(UniformDetail.objects.filter(uniform_code='UAT-UNI-001').count(), 1)
        self.assertEqual(UniformDetail.objects.filter(uniform_code='UAT-UNI-002').count(), 1)
        replacement = UniformDetail.objects.get(uniform_code='UAT-UNI-004')
        self.assertEqual(replacement.replaces_uniform.uniform_code, 'UAT-UNI-003')
        self.assertTrue(
            AssetAssignment.objects.filter(
                asset=replacement.asset,
                employee=final_employee,
                returned_at__isnull=True,
            ).exists()
        )

        self.assertTrue(AssetCategory.objects.filter(code='UAT-COMPUTER').exists())
        self.assertTrue(workOrder.objects.filter(prismID='UAT-PRJ').exists())
        self.assertEqual(Provider.objects.filter(code__in=['UAT-PROV-A', 'UAT-PROV-B']).count(), 2)
        gloves = ConsumableMaterial.objects.get(code='UAT-CONS-GLOVES')
        self.assertEqual(
            ConsumableLot.objects.filter(
                material=gloves,
                lot_code='UAT-LOT-GLOVES',
            ).values('provider_id').distinct().count(),
            2,
        )
        safety_lot = ConsumableLot.objects.get(
            material__code='UAT-CONS-SAFETY',
            lot_code='UAT-LOT-SAFETY',
        )
        safety_lot.refresh_from_db()
        self.assertEqual(safety_lot.quantity_on_hand, Decimal('16.00'))
        self.assertEqual(
            ConsumableMovement.objects.filter(lot=safety_lot).count(),
            4,
        )

        self.assertTrue(CaptureDevice.objects.filter(device_identifier='uat-agent-active', is_active=True).exists())
        self.assertTrue(CaptureDevice.objects.filter(device_identifier='uat-agent-revoked', is_active=False).exists())

        asset_count = Asset.objects.count()
        movement_count = ConsumableMovement.objects.count()
        assignment_count = AssetAssignment.objects.count()
        self.run_seed(volume_assets=5)

        self.assertEqual(Asset.objects.count(), asset_count)
        self.assertEqual(ConsumableMovement.objects.count(), movement_count)
        self.assertEqual(AssetAssignment.objects.count(), assignment_count)
        safety_lot.refresh_from_db()
        self.assertEqual(safety_lot.quantity_on_hand, Decimal('16.00'))
        self.assertEqual(Asset.objects.filter(inventory_number__startswith='UAT-VOL-').count(), 5)
        self.assertEqual(CaptureDevice.objects.filter(device_identifier='uat-agent-active').count(), 1)

    def test_seed_rerun_renews_expired_capture_token(self):
        self.run_seed()
        device = CaptureDevice.objects.get(device_identifier='uat-agent-active')
        device.expires_at = timezone.now() - timedelta(days=1)
        device.save(update_fields=('expires_at',))
        self.run_seed()
        device.refresh_from_db()
        self.assertTrue(device.is_active)
        self.assertFalse(device.is_expired(timezone.now()))

    def test_seed_requires_confirmation(self):
        with self.assertRaisesMessage(Exception, 'Use --confirm'):
            call_command('seed_assets_uat', stdout=StringIO())
