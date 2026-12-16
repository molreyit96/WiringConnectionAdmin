import hashlib
import os
import secrets
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from assets import services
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
    WarehouseMovement,
)
from workOrder.models import Employee, Locations, employeeLocation, workOrder


UAT_MARKER = 'seed_assets_uat'
UAT_PASSWORD_ENV = 'ASSETS_UAT_SEED_PASSWORD'


def _upsert_location(location_id, name, city):
    location, _ = Locations.objects.update_or_create(
        LocationID=location_id,
        defaults={
            'name': name,
            'city': city,
            'is_active': True,
            'employee_rate': Decimal('0.00'),
        },
    )
    return location


def _upsert_user(username, first_name, last_name, email, password, staff=False, superuser=False):
    user, created = User.objects.get_or_create(username=username)
    user.first_name = first_name
    user.last_name = last_name
    user.email = email
    user.is_active = True
    user.is_staff = staff
    user.is_superuser = superuser
    if password:
        user.set_password(password)
    elif created:
        user.set_unusable_password()
    user.save()
    return user


def _upsert_employee(employee_id, user, location, first_name, last_name, **flags):
    employee, _ = Employee.objects.get_or_create(employeeID=employee_id)
    employee.user = user
    employee.Location = location
    employee.first_name = first_name
    employee.last_name = last_name
    employee.email = user.email if user else f'{first_name.lower()}.{last_name.lower()}@uat.local'
    employee.is_active = flags.get('is_active', True)
    employee.is_admin = flags.get('is_admin', False)
    employee.is_superAdmin = flags.get('is_superAdmin', False)
    employee.is_manager = flags.get('is_manager', False)
    employee.is_supervisor = flags.get('is_supervisor', False)
    employee.is_read_only = flags.get('is_read_only', False)
    employee.is_asset_cost_manager = flags.get('is_asset_cost_manager', False)
    employee.is_mobile = flags.get('is_mobile', False)
    employee.accounts_payable = flags.get('accounts_payable', False)
    employee.termination_date = flags.get('termination_date')
    employee.hourly_rate = flags.get('hourly_rate', '25.00')
    employee.save()
    return employee


def _upsert_category(code, name, kind, **defaults):
    category, _ = AssetCategory.objects.update_or_create(
        code=code,
        defaults={
            'name': name,
            'kind': kind,
            'is_active': True,
            **defaults,
        },
    )
    return category


def _upsert_warehouse(code, name, warehouse_type, parent=None, is_central=False):
    warehouse, _ = Warehouse.objects.update_or_create(
        code=code,
        defaults={
            'name': name,
            'warehouse_type': warehouse_type,
            'parent': parent,
            'is_central': is_central,
            'is_active': True,
            'address': 'UAT staging',
        },
    )
    return warehouse


def _asset_by_inventory(inventory_number):
    return Asset.objects.filter(inventory_number=inventory_number).first()


def _ensure_asset(user, category, warehouse, inventory_number, name, **defaults):
    asset = _asset_by_inventory(inventory_number)
    if asset:
        return asset, False
    data = {
        'category': category,
        'current_warehouse': warehouse,
        'inventory_number': inventory_number,
        'name': name,
        'serial_number': defaults.pop('serial_number', inventory_number),
        'brand': defaults.pop('brand', 'UAT'),
        'model': defaults.pop('model', 'Staging'),
        **defaults,
    }
    return services.create_asset(user, data), True


def _ensure_vehicle(user, category, warehouse, inventory_number, data):
    asset = _asset_by_inventory(inventory_number)
    if asset:
        if hasattr(asset, 'vehicle_detail'):
            services.update_vehicle(user, asset, data)
        return asset, False
    payload = {
        'category': category,
        'current_warehouse': warehouse,
        'inventory_number': inventory_number,
        'serial_number': data.get('serial_number', inventory_number),
        **data,
    }
    return services.create_vehicle(user, payload), True


def _ensure_uniform(user, category, warehouse, uniform_code, data):
    detail = UniformDetail.objects.select_related('asset').filter(uniform_code=uniform_code).first()
    if detail:
        return detail.asset, False
    payload = {
        'category': category,
        'current_warehouse': warehouse,
        'uniform_code': uniform_code,
        **data,
    }
    return services.create_uniform_unit(user, payload), True


def _ensure_assignment(user, asset, employee, location):
    assignment = AssetAssignment.objects.filter(
        asset=asset,
        returned_at__isnull=True,
    ).first()
    if assignment:
        return assignment, False
    return services.assign_asset(user, asset, employee, location=location), True


def _ensure_moved(user, asset, warehouse, reason):
    asset.refresh_from_db()
    if asset.current_warehouse_id == warehouse.pk:
        return asset, False
    return services.move_asset(user, asset, warehouse, reason), True


def _ensure_provider(code, name, contact_name, email):
    provider, _ = Provider.objects.update_or_create(
        code=code,
        defaults={
            'name': name,
            'contact_name': contact_name,
            'email': email,
            'is_active': True,
        },
    )
    return provider


def _ensure_material(code, name, unit, ownership, minimum_stock):
    material, _ = ConsumableMaterial.objects.update_or_create(
        code=code,
        defaults={
            'name': name,
            'unit_of_measure': unit,
            'ownership': ownership,
            'minimum_stock': Decimal(minimum_stock),
            'is_active': True,
        },
    )
    return material


def _ensure_receipt(user, material, provider, warehouse, project, lot_code, quantity, unit_cost, date_value):
    lot = ConsumableLot.objects.filter(
        material=material,
        provider=provider,
        warehouse=warehouse,
        lot_code=lot_code,
    ).first()
    if lot:
        return lot, False
    lot = services.receive_consumable(
        user,
        {
            'material': material,
            'provider': provider,
            'warehouse': warehouse,
            'project': project,
            'lot_code': lot_code,
            'quantity': Decimal(quantity),
            'unit_cost': Decimal(unit_cost) if unit_cost is not None else None,
            'received_date': date_value,
            'notes': f'{UAT_MARKER} receipt',
        },
    )
    return lot, True


def _ensure_movement(user, lot, marker, callback):
    if ConsumableMovement.objects.filter(lot=lot, notes=marker).exists():
        return False
    callback()
    return True


def _hash_token(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def _ensure_capture_device(actor, user, name, identifier, active=True):
    device = CaptureDevice.objects.filter(device_identifier=identifier).first()
    token = None
    if device:
        token = secrets.token_urlsafe(32)
        device.user = user
        device.device_name = name
        device.token_hash = _hash_token(token)
        device.is_active = True
        device.revoked_at = None
        device.last_seen_at = None
        device.save()
        services.write_audit(
            entity_type='capture_device',
            entity_id=device.pk,
            action='update',
            user=actor,
            after={
                'device_identifier': device.device_identifier,
                'user_id': device.user_id,
                'is_active': device.is_active,
            },
            reason=f'{UAT_MARKER} token rotated',
        )
    else:
        device, token = services.issue_capture_device(
            user,
            name,
            identifier,
            created_by=actor,
        )
    if not active:
        services.revoke_capture_device(actor, device)
        token = None
    return device, token


def _seed_volume_assets(user, category, warehouse, count):
    if count <= 0:
        return 0
    existing = set(
        Asset.objects.filter(inventory_number__startswith='UAT-VOL-').values_list(
            'inventory_number',
            flat=True,
        )
    )
    assets = []
    for index in range(1, count + 1):
        inventory_number = f'UAT-VOL-{index:04d}'
        if inventory_number in existing:
            continue
        assets.append(
            Asset(
                category=category,
                name=f'UAT Volume Asset {index:04d}',
                inventory_number=inventory_number,
                serial_number='',
                status='available',
                current_warehouse=warehouse,
                created_by=user,
                updated_by=user,
                brand='UAT',
                model='Volume',
            )
        )
    if not assets:
        return 0
    Asset.objects.bulk_create(assets, batch_size=200)
    created = list(
        Asset.objects.filter(
            inventory_number__in=[asset.inventory_number for asset in assets],
        )
    )
    WarehouseMovement.objects.bulk_create(
        [
            WarehouseMovement(
                asset=asset,
                to_warehouse=warehouse,
                movement_type='entry',
                reason='UAT volume seed entry',
                created_by=user,
            )
            for asset in created
        ],
        batch_size=200,
    )
    return len(created)


class Command(BaseCommand):
    help = 'Create idempotent staging data for Asset Inventory UAT.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Required. Confirms that UAT data may be written to this database.',
        )
        parser.add_argument(
            '--password',
            default=None,
            help=f'Password for UAT users. Defaults to the {UAT_PASSWORD_ENV} environment variable.',
        )
        parser.add_argument(
            '--volume-assets',
            type=int,
            default=0,
            help='Create N extra assets for performance tests. Defaults to 0.',
        )

    def handle(self, *args, **options):
        if not options['confirm']:
            raise CommandError('Use --confirm to write UAT staging data.')
        volume_assets = options['volume_assets']
        if volume_assets < 0:
            raise CommandError('--volume-assets must be zero or greater.')
        password = options['password'] or os.environ.get(UAT_PASSWORD_ENV)
        if not password:
            self.stdout.write(
                self.style.WARNING(
                    f'No password supplied; created users will have unusable passwords. '
                    f'Set {UAT_PASSWORD_ENV} or pass --password.',
                ),
            )

        active_token = None
        with transaction.atomic():
            north = _upsert_location(9001, 'UAT North', 'North City')
            south = _upsert_location(9002, 'UAT South', 'South City')
            additional = _upsert_location(9003, 'UAT Additional', 'Remote')

            superadmin_user = _upsert_user(
                'uat.superadmin',
                'UAT',
                'Super Admin',
                'uat.superadmin@uat.local',
                password,
                staff=True,
                superuser=True,
            )
            admin_user = _upsert_user(
                'uat.admin',
                'UAT',
                'Admin',
                'uat.admin@uat.local',
                password,
                staff=True,
            )
            manager_user = _upsert_user(
                'uat.manager',
                'UAT',
                'Manager',
                'uat.manager@uat.local',
                password,
            )
            supervisor_user = _upsert_user(
                'uat.supervisor',
                'UAT',
                'Supervisor',
                'uat.supervisor@uat.local',
                password,
            )
            final_user = _upsert_user(
                'uat.user',
                'UAT',
                'Final User',
                'uat.user@uat.local',
                password,
            )
            readonly_user = _upsert_user(
                'uat.readonly',
                'UAT',
                'Read Only',
                'uat.readonly@uat.local',
                password,
                staff=True,
            )

            _upsert_employee(
                9001,
                superadmin_user,
                north,
                'UAT',
                'Super Admin',
                is_superAdmin=True,
                is_admin=True,
                is_asset_cost_manager=True,
            )
            _upsert_employee(
                9002,
                admin_user,
                north,
                'UAT',
                'Admin',
                is_admin=True,
                is_asset_cost_manager=False,
            )
            _upsert_employee(
                9003,
                manager_user,
                north,
                'UAT',
                'Manager',
                is_manager=True,
            )
            supervisor_employee = _upsert_employee(
                9004,
                supervisor_user,
                south,
                'UAT',
                'Supervisor',
                is_supervisor=True,
            )
            final_employee = _upsert_employee(
                9005,
                final_user,
                north,
                'UAT',
                'Final User',
            )
            readonly = _upsert_employee(
                9006,
                readonly_user,
                north,
                'UAT',
                'Read Only',
                is_admin=True,
                is_read_only=True,
            )
            inactive_valid = _upsert_employee(
                9007,
                None,
                north,
                'UAT',
                'Inactive Valid',
            )
            inactive_invalid = _upsert_employee(
                9008,
                None,
                north,
                'UAT',
                'Inactive Invalid',
            )

            employeeLocation.objects.get_or_create(
                employeeID=final_employee,
                LocationID=additional,
                defaults={
                    'created_date': timezone.now(),
                    'createdBy': UAT_MARKER,
                },
            )

            central = Warehouse.objects.filter(
                is_central=True,
                is_active=True,
            ).exclude(code='UAT-CENTRAL').order_by('id').first()
            if central is None:
                central = _upsert_warehouse('UAT-CENTRAL', 'UAT Central', 'central', is_central=True)
            secondary = _upsert_warehouse(
                'UAT-SECONDARY',
                'UAT Secondary',
                'secondary',
                parent=central,
            )
            discontinued = _upsert_warehouse(
                'UAT-DISCONTINUED',
                'UAT Discontinued',
                'discontinued',
            )

            computer = _upsert_category(
                'UAT-COMPUTER',
                'UAT Computer',
                'computer',
                requires_serial=True,
                requires_inventory_number=True,
                requires_technical_sheet=True,
            )
            tablet = _upsert_category(
                'UAT-TABLET',
                'UAT Tablet',
                'tablet',
                requires_serial=True,
                requires_inventory_number=True,
                requires_technical_sheet=True,
            )
            peripheral = _upsert_category(
                'UAT-PERIPHERAL',
                'UAT Peripheral',
                'peripheral',
                requires_serial=False,
                requires_inventory_number=True,
                requires_technical_sheet=False,
            )
            furniture = _upsert_category(
                'UAT-FURNITURE',
                'UAT Furniture',
                'furniture',
                requires_serial=False,
                requires_inventory_number=True,
                requires_technical_sheet=False,
            )
            uniform_category = _upsert_category(
                'UAT-UNIFORM',
                'UAT Uniform',
                'uniform',
                requires_serial=False,
                requires_inventory_number=False,
                requires_technical_sheet=False,
            )
            vehicle_category = _upsert_category(
                'UAT-VEHICLE',
                'UAT Vehicle',
                'vehicle',
                requires_serial=False,
                requires_inventory_number=True,
                requires_technical_sheet=False,
            )

            complete, _ = _ensure_asset(
                superadmin_user,
                computer,
                central,
                'UAT-ACT-LAPTOP-FULL',
                'UAT Laptop Complete',
                brand='Lenovo',
                model='ThinkPad UAT',
                serial_number='UAT-SN-LAPTOP-FULL',
                acquisition_cost=Decimal('1500.00'),
                replacement_cost=Decimal('1200.00'),
                supplier='UAT Provider',
                purchase_date=timezone.localdate() - timedelta(days=365),
            )
            services.update_computer_detail(
                superadmin_user,
                complete,
                {
                    'hostname': 'UAT-LAPTOP-FULL',
                    'os_name': 'Windows',
                    'os_version': '11 Pro',
                    'architecture': 'x64',
                    'processor': 'Intel Core i7',
                    'cores': 8,
                    'threads': 16,
                    'ram_total_mb': 32768,
                    'disks': [{'model': 'NVMe', 'size_gb': 1024}],
                    'gpu': 'Intel Iris Xe',
                    'mac_addresses': ['00:11:22:33:44:55'],
                },
            )

            incomplete, _ = _ensure_asset(
                superadmin_user,
                computer,
                central,
                'UAT-ACT-LAPTOP-INCOMPLETE',
                'UAT Laptop Incomplete',
                brand='HP',
                model='ProBook UAT',
                serial_number='UAT-SN-LAPTOP-INCOMPLETE',
            )

            no_serial, _ = _ensure_asset(
                superadmin_user,
                peripheral,
                central,
                'UAT-ACT-NO-SERIAL',
                'UAT Peripheral Without Serial',
                serial_number='',
                brand='Logitech',
                model='UAT Mouse',
            )

            manual_inventory, _ = _ensure_asset(
                superadmin_user,
                tablet,
                central,
                'UAT-ACT-MANUAL-INVENTORY',
                'UAT Tablet Manual Inventory',
                brand='Samsung',
                model='Tab UAT',
                serial_number='UAT-SN-TABLET',
            )

            secondary_asset, _ = _ensure_asset(
                superadmin_user,
                peripheral,
                central,
                'UAT-ACT-SECONDARY',
                'UAT Secondary Warehouse Asset',
                serial_number='UAT-SN-SECONDARY',
            )
            _ensure_moved(superadmin_user, secondary_asset, secondary, 'UAT seed transfer to secondary')

            south_asset, _ = _ensure_asset(
                superadmin_user,
                tablet,
                central,
                'UAT-ACT-SOUTH',
                'UAT South Tablet',
                brand='Apple',
                model='iPad UAT',
                serial_number='UAT-SN-SOUTH',
            )
            _ensure_assignment(admin_user, south_asset, supervisor_employee, south)

            final_asset, _ = _ensure_asset(
                superadmin_user,
                computer,
                central,
                'UAT-ACT-ASSIGNED-USER',
                'UAT Final User Laptop',
                brand='Dell',
                model='Latitude UAT',
                serial_number='UAT-SN-ASSIGNED-USER',
            )
            _ensure_assignment(manager_user, final_asset, final_employee, north)

            inactive_asset_valid, _ = _ensure_asset(
                superadmin_user,
                peripheral,
                central,
                'UAT-ACT-INACTIVE-VALID',
                'UAT Inactive Valid Asset',
                serial_number='UAT-SN-INACTIVE-VALID',
            )
            _ensure_assignment(admin_user, inactive_asset_valid, inactive_valid, north)

            inactive_asset_invalid, _ = _ensure_asset(
                superadmin_user,
                peripheral,
                central,
                'UAT-ACT-INACTIVE-INVALID',
                'UAT Inactive Invalid Asset',
                serial_number='UAT-SN-INACTIVE-INVALID',
            )
            _ensure_assignment(admin_user, inactive_asset_invalid, inactive_invalid, north)

            discontinued_asset, _ = _ensure_asset(
                superadmin_user,
                furniture,
                central,
                'UAT-ACT-DISCONTINUED',
                'UAT Discontinued Asset',
                serial_number='',
            )
            discontinued_asset.refresh_from_db()
            if discontinued_asset.status != 'discontinued':
                services.discontinue_asset(
                    superadmin_user,
                    discontinued_asset,
                    discontinued,
                    'UAT seed discontinuation',
                    final_status='discontinued',
                )

            retired_asset, _ = _ensure_asset(
                superadmin_user,
                furniture,
                central,
                'UAT-ACT-RETIRED',
                'UAT Retired Asset',
                serial_number='',
            )
            retired_asset.refresh_from_db()
            if retired_asset.status != 'retired':
                services.discontinue_asset(
                    superadmin_user,
                    retired_asset,
                    discontinued,
                    'UAT seed retirement',
                    final_status='retired',
                )

            today = timezone.localdate()
            _ensure_vehicle(
                superadmin_user,
                vehicle_category,
                central,
                'UAT-VEH-001',
                {
                    'name': 'UAT Vehicle 001',
                    'serial_number': 'UAT-SN-VEH-001',
                    'license_plate': 'UAT-001',
                    'vin': 'UATVIN00000000001',
                    'year': today.year - 2,
                    'color': 'White',
                    'vehicle_type': 'Pickup',
                    'mileage': 15000,
                    'soat_number': 'UAT-SOAT-001',
                    'soat_expiry': today + timedelta(days=15),
                    'technomechanical_number': 'UAT-TEC-001',
                    'technomechanical_expiry': today + timedelta(days=30),
                    'insurance_number': 'UAT-INS-001',
                    'insurance_expiry': today + timedelta(days=45),
                    'acquisition_cost': Decimal('25000.00'),
                    'replacement_cost': Decimal('22000.00'),
                    'supplier': 'UAT Vehicles',
                },
            )

            uniform_available, _ = _ensure_uniform(
                superadmin_user,
                uniform_category,
                central,
                'UAT-UNI-001',
                {
                    'name': 'UAT Shirt M',
                    'garment_type': 'Shirt',
                    'size': 'M',
                    'lot_code': 'UAT-LOT-A',
                    'color': 'Blue',
                },
            )
            uniform_assigned, _ = _ensure_uniform(
                superadmin_user,
                uniform_category,
                central,
                'UAT-UNI-002',
                {
                    'name': 'UAT Shirt L',
                    'garment_type': 'Shirt',
                    'size': 'L',
                    'lot_code': 'UAT-LOT-B',
                    'color': 'Blue',
                },
            )
            uniform_replaced, _ = _ensure_uniform(
                superadmin_user,
                uniform_category,
                central,
                'UAT-UNI-003',
                {
                    'name': 'UAT Pants M',
                    'garment_type': 'Pants',
                    'size': 'M',
                    'lot_code': 'UAT-LOT-B',
                    'color': 'Navy',
                },
            )
            uniform_replacement, _ = _ensure_uniform(
                superadmin_user,
                uniform_category,
                central,
                'UAT-UNI-004',
                {
                    'name': 'UAT Pants L',
                    'garment_type': 'Pants',
                    'size': 'L',
                    'lot_code': 'UAT-LOT-A',
                    'color': 'Navy',
                },
            )
            _ensure_assignment(admin_user, uniform_assigned, final_employee, north)
            replacement_detail = UniformDetail.objects.get(asset=uniform_replacement)
            old_detail = UniformDetail.objects.get(asset=uniform_replaced)
            if replacement_detail.replaces_uniform_id != old_detail.pk:
                old_assignment = AssetAssignment.objects.filter(
                    asset=uniform_replaced,
                    returned_at__isnull=True,
                ).first()
                if not old_assignment:
                    old_assignment, _ = _ensure_assignment(
                        admin_user,
                        uniform_replaced,
                        final_employee,
                        north,
                    )
                services.replace_uniform(
                    admin_user,
                    old_assignment,
                    uniform_replacement,
                    'UAT seed uniform replacement',
                )

            project, _ = workOrder.objects.get_or_create(
                prismID='UAT-PRJ',
                workOrderId='UAT-WO-001',
                PO='UAT-PO-001',
                defaults={
                    'JobName': 'UAT Project',
                    'Status': '2',
                    'Location': north,
                    'created_date': timezone.now(),
                    'createdBy': UAT_MARKER,
                },
            )
            provider_a = _ensure_provider(
                'UAT-PROV-A',
                'UAT Provider A',
                'Contact A',
                'provider.a@uat.local',
            )
            provider_b = _ensure_provider(
                'UAT-PROV-B',
                'UAT Provider B',
                'Contact B',
                'provider.b@uat.local',
            )
            gloves = _ensure_material(
                'UAT-CONS-GLOVES',
                'UAT Safety Gloves',
                'pair',
                'company',
                '20.00',
            )
            safety = _ensure_material(
                'UAT-CONS-SAFETY',
                'UAT Third Party Harness',
                'unit',
                'third_party',
                '2.00',
            )
            gloves_a, _ = _ensure_receipt(
                superadmin_user,
                gloves,
                provider_a,
                central,
                project,
                'UAT-LOT-GLOVES',
                '5',
                '8.50',
                today - timedelta(days=10),
            )
            gloves_b, _ = _ensure_receipt(
                superadmin_user,
                gloves,
                provider_b,
                central,
                project,
                'UAT-LOT-GLOVES',
                '10',
                '9.00',
                today - timedelta(days=9),
            )
            safety_lot, _ = _ensure_receipt(
                superadmin_user,
                safety,
                provider_b,
                central,
                project,
                'UAT-LOT-SAFETY',
                '20',
                '45.00',
                today - timedelta(days=8),
            )
            _ensure_movement(
                superadmin_user,
                safety_lot,
                f'{UAT_MARKER} consumption',
                lambda: services.consume_consumable(
                    superadmin_user,
                    safety_lot,
                    Decimal('3'),
                    project,
                    final_employee,
                    notes=f'{UAT_MARKER} consumption',
                ),
            )
            _ensure_movement(
                superadmin_user,
                safety_lot,
                f'{UAT_MARKER} return',
                lambda: services.return_consumable(
                    superadmin_user,
                    safety_lot,
                    Decimal('1'),
                    project=project,
                    employee=final_employee,
                    notes=f'{UAT_MARKER} return',
                ),
            )
            _ensure_movement(
                superadmin_user,
                safety_lot,
                f'{UAT_MARKER} adjustment',
                lambda: services.adjust_consumable(
                    superadmin_user,
                    safety_lot,
                    Decimal('2'),
                    'decrease',
                    'UAT seed stock adjustment',
                    notes=f'{UAT_MARKER} adjustment',
                ),
            )

            active_device, active_token = _ensure_capture_device(
                superadmin_user,
                superadmin_user,
                'UAT Active Agent',
                'uat-agent-active',
            )
            _ensure_capture_device(
                superadmin_user,
                admin_user,
                'UAT Revoked Agent',
                'uat-agent-revoked',
                active=False,
            )

            volume_created = _seed_volume_assets(
                superadmin_user,
                peripheral,
                central,
                volume_assets,
            )

            inactive_valid.is_active = False
            inactive_valid.termination_date = (today - timedelta(days=30)).isoformat()
            inactive_valid.save(update_fields=('is_active', 'termination_date'))
            inactive_invalid.is_active = False
            inactive_invalid.termination_date = 'not-a-valid-date'
            inactive_invalid.save(update_fields=('is_active', 'termination_date'))

        self.stdout.write(
            self.style.SUCCESS(
                'UAT seed complete. '
                f'Volume assets created: {volume_created}. '
                f'Active capture device: {active_device.device_identifier}.',
            ),
        )
        if active_token:
            self.stdout.write(f'Active capture token: {active_token}')
        self.stdout.write(
            'UAT users: uat.superadmin, uat.admin, uat.manager, '
            'uat.supervisor, uat.user, uat.readonly.',
        )
        if password:
            self.stdout.write('UAT user passwords were set from the supplied value.')
