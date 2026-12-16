from importlib import import_module

from django.apps import apps as django_apps
from django.test import TestCase

from assets.models import AssetCategory, Warehouse


seed_migration = import_module('assets.migrations.0003_seed_catalogs')

EXPECTED_CATEGORIES = {
    'COMPUTER': ('computer', True, True, True),
    'TABLET': ('tablet', True, True, True),
    'PERIPHERAL': ('peripheral', False, True, False),
    'FURNITURE': ('furniture', False, True, False),
    'UNIFORM': ('uniform', False, False, False),
    'VEHICLE': ('vehicle', False, True, False),
    'OTHER': ('other', False, True, False),
}


class CatalogSeedMigrationTests(TestCase):
    def test_categories_are_seeded_with_expected_flags(self):
        for code, (kind, serial, inventory, sheet) in EXPECTED_CATEGORIES.items():
            category = AssetCategory.objects.get(code=code)
            self.assertEqual(category.kind, kind)
            self.assertEqual(category.requires_serial, serial, code)
            self.assertEqual(category.requires_inventory_number, inventory, code)
            self.assertEqual(category.requires_technical_sheet, sheet, code)
            self.assertTrue(category.is_active)

    def test_central_and_discontinued_warehouses_are_seeded(self):
        central = Warehouse.objects.get(code='CENTRAL')
        self.assertEqual(central.warehouse_type, 'central')
        self.assertTrue(central.is_central)
        self.assertTrue(central.is_active)
        discontinued = Warehouse.objects.get(code='DISCONTINUED')
        self.assertEqual(discontinued.warehouse_type, 'discontinued')
        self.assertFalse(discontinued.is_central)
        self.assertEqual(discontinued.parent, central)

    def test_seed_is_idempotent_and_keeps_edits(self):
        AssetCategory.objects.filter(code='COMPUTER').update(name='Laptops')
        seed_migration.seed_catalogs(django_apps, None)
        seed_migration.seed_catalogs(django_apps, None)
        self.assertEqual(AssetCategory.objects.filter(code__in=EXPECTED_CATEGORIES).count(), 7)
        self.assertEqual(Warehouse.objects.filter(code__in=('CENTRAL', 'DISCONTINUED')).count(), 2)
        self.assertEqual(AssetCategory.objects.get(code='COMPUTER').name, 'Laptops')

    def test_seed_reuses_existing_active_central(self):
        Warehouse.objects.filter(code__in=('CENTRAL', 'DISCONTINUED')).delete()
        existing = Warehouse.objects.create(
            code='MAIN',
            name='Main',
            warehouse_type='central',
            is_central=True,
        )
        seed_migration.seed_catalogs(django_apps, None)
        self.assertFalse(Warehouse.objects.filter(code='CENTRAL').exists())
        self.assertEqual(Warehouse.objects.get(code='DISCONTINUED').parent, existing)
