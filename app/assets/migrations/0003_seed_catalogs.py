from django.db import migrations


CATEGORIES = (
    ('COMPUTER', 'Computers', 'computer', True, True, True),
    ('TABLET', 'Tablets', 'tablet', True, True, True),
    ('PERIPHERAL', 'Peripherals', 'peripheral', False, True, False),
    ('FURNITURE', 'Furniture', 'furniture', False, True, False),
    ('UNIFORM', 'Uniforms', 'uniform', False, False, False),
    ('VEHICLE', 'Vehicles', 'vehicle', False, True, False),
    ('OTHER', 'Other', 'other', False, True, False),
)


def seed_catalogs(apps, schema_editor):
    AssetCategory = apps.get_model('assets', 'AssetCategory')
    Warehouse = apps.get_model('assets', 'Warehouse')

    for code, name, kind, serial, inventory, sheet in CATEGORIES:
        AssetCategory.objects.get_or_create(
            code=code,
            defaults={
                'name': name,
                'kind': kind,
                'requires_serial': serial,
                'requires_inventory_number': inventory,
                'requires_technical_sheet': sheet,
                'is_active': True,
            },
        )

    central = Warehouse.objects.filter(is_central=True, is_active=True).order_by('id').first()
    if central is None:
        central, _ = Warehouse.objects.get_or_create(
            code='CENTRAL',
            defaults={
                'name': 'Central Warehouse',
                'warehouse_type': 'central',
                'is_central': True,
                'is_active': True,
            },
        )

    Warehouse.objects.get_or_create(
        code='DISCONTINUED',
        defaults={
            'name': 'Discontinued Warehouse',
            'warehouse_type': 'discontinued',
            'parent': central,
            'is_central': False,
            'is_active': True,
        },
    )


class Migration(migrations.Migration):

    dependencies = [
        ('assets', '0002_consumablemovement_direction'),
    ]

    operations = [
        migrations.RunPython(seed_catalogs, migrations.RunPython.noop),
    ]
