import base64
import re
import zlib

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from assets import capture_script, register_scan_script, self_scan_script, services
from assets.models import AssetAuditLog, AssetVersion, CaptureTicket, ComputerAssetDetail
from assets.tests_register_scan import RegisterScanFixtures
from assets.tests_software import SoftwareCaptureFixtures


class RegisterScanBrandModelTests(RegisterScanFixtures, TestCase):
    def test_new_asset_stores_brand_and_model(self):
        outcome, asset, _ = self.scan(brand='Dell Inc.', model='Latitude 5420')
        self.assertEqual(outcome, 'registered')
        asset.refresh_from_db()
        self.assertEqual(asset.brand, 'Dell Inc.')
        self.assertEqual(asset.model, 'Latitude 5420')
        creado = AssetAuditLog.objects.get(entity_type='asset', entity_id=str(asset.pk), action='create')
        self.assertEqual(creado.after['brand'], 'Dell Inc.')
        self.assertEqual(creado.after['model'], 'Latitude 5420')

    def test_generic_brand_and_model_are_ignored(self):
        _, asset, _ = self.scan(brand='To Be Filled By O.E.M.', model='System Product Name')
        asset.refresh_from_db()
        self.assertFalse(asset.brand)
        self.assertFalse(asset.model)

    def test_existing_asset_fills_only_empty_brand_and_model(self):
        propio = self.asset('SN-OLD-1', brand='HP', model='')
        self.assign(propio, self.employee)
        self.scan(serial_number='SN-OLD-1', brand='Dell Inc.', model='Latitude 5420')
        propio.refresh_from_db()
        self.assertEqual(propio.brand, 'HP')
        self.assertEqual(propio.model, 'Latitude 5420')
        version = AssetVersion.objects.filter(asset=propio).latest('version_number')
        self.assertEqual(version.changed_fields['asset'], {'model': 'Latitude 5420'})
        captura = AssetAuditLog.objects.filter(
            entity_type='asset', entity_id=str(propio.pk), action='self_capture',
        ).latest('id')
        self.assertEqual(captura.before['model'], '')
        self.assertEqual(captura.after['model'], 'Latitude 5420')

    def test_confirmed_transfer_fills_empty_brand(self):
        ajeno = self.asset('SN-OLD-1')
        self.assign(ajeno, self.owner)
        self.scan(serial_number='SN-OLD-1', brand='LENOVO', model='ThinkPad T14')
        ticket = CaptureTicket.objects.get(purpose='register')
        services.confirm_scan_transfer(self.user, ticket)
        ajeno.refresh_from_db()
        self.assertEqual(ajeno.brand, 'LENOVO')
        self.assertEqual(ajeno.model, 'ThinkPad T14')


class SelfScanBrandModelTests(SoftwareCaptureFixtures, TestCase):
    def test_self_scan_fills_empty_brand_and_model(self):
        _ticket, token = services.issue_scan_ticket(self.user, self.assignment)
        _asset, resultado = services.self_scan_capture(
            token,
            self.payload(brand='Dell Inc.', model='OptiPlex 7090', agent_version='self-scan-1.2'),
        )
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.brand, 'Dell Inc.')
        self.assertEqual(self.asset.model, 'OptiPlex 7090')
        self.assertIn('brand', resultado['updated_fields'])
        self.assertIn('model', resultado['updated_fields'])

    def test_self_scan_keeps_existing_brand(self):
        self.asset.brand = 'HP'
        self.asset.model = 'EliteBook 840'
        self.asset.save()
        _ticket, token = services.issue_scan_ticket(self.user, self.assignment)
        _asset, resultado = services.self_scan_capture(token, self.payload(brand='Dell Inc.', model='Latitude'))
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.brand, 'HP')
        self.assertEqual(self.asset.model, 'EliteBook 840')
        self.assertNotIn('brand', resultado['updated_fields'])


class AgentCaptureBrandModelTests(SoftwareCaptureFixtures, TestCase):
    def test_agent_capture_fills_empty_brand_and_model(self):
        _asset, _created, resultado = services.capture_asset(
            self.device,
            self.payload(brand='Dell Inc.', model='Latitude 5420'),
        )
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.brand, 'Dell Inc.')
        self.assertEqual(self.asset.model, 'Latitude 5420')
        self.assertIn('brand', resultado['updated_fields'])
        captura = AssetAuditLog.objects.filter(
            entity_type='asset', entity_id=str(self.asset.pk), action='agent_capture',
        ).latest('id')
        self.assertEqual(captura.after['brand'], 'Dell Inc.')

    def test_agent_capture_keeps_existing_model(self):
        self.asset.model = 'Manual model'
        self.asset.save()
        services.capture_asset(self.device, self.payload(brand='Dell Inc.', model='Latitude 5420'))
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.brand, 'Dell Inc.')
        self.assertEqual(self.asset.model, 'Manual model')

    def test_agent_draft_stores_brand_and_model(self):
        payload = self.payload(serial_number='SN-DRAFT-9', brand='HP', model='ProDesk 400')
        payload.pop('asset_id')
        asset, created, _ = services.capture_asset(self.device, payload)
        self.assertTrue(created)
        asset.refresh_from_db()
        self.assertEqual(asset.brand, 'HP')
        self.assertEqual(asset.model, 'ProDesk 400')

    def test_agent_capture_rejects_brand_that_is_not_text(self):
        with self.assertRaises(services.AssetValidationError):
            services.capture_asset(self.device, self.payload(brand=['Dell']))


class TechnicalSheetDeviceTypeViewTests(SoftwareCaptureFixtures, TestCase):
    def setUp(self):
        super().setUp()
        ComputerAssetDetail.objects.create(
            asset=self.asset,
            hostname='WC-SOFT-01',
            device_type='laptop',
            peripherals=[
                {'kind': 'monitor', 'name': 'DELL P2217H', 'manufacturer': 'DEL', 'serial_number': 'MON-77'},
                {'kind': 'mouse', 'name': 'USB Mouse', 'manufacturer': 'Logitech', 'serial_number': ''},
            ],
        )
        self.url = reverse('assets:asset_detail', args=[self.asset.pk])

    def test_admin_sees_device_type_and_peripherals(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(self.url)
        self.assertContains(response, 'Device type')
        self.assertContains(response, 'Laptop')
        self.assertContains(response, 'DELL P2217H')
        self.assertContains(response, 'MON-77')
        self.assertContains(response, 'Logitech')

    def test_assigned_user_sees_device_type_and_peripherals(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertContains(response, 'Device type')
        self.assertContains(response, 'DELL P2217H')

    def test_without_peripherals_shows_empty_message(self):
        ComputerAssetDetail.objects.filter(asset=self.asset).update(peripherals=[], device_type=None)
        self.client.force_login(self.admin_user)
        response = self.client.get(self.url)
        self.assertContains(response, 'No peripherals detected')

    def pdf_text(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:asset_technical_pdf', args=[self.asset.pk]))
        self.assertEqual(response.status_code, 200)
        partes = []
        for bloque in re.findall(rb'stream\r?\n(.*?)endstream', response.content, re.S):
            bloque = bloque.strip()
            if bloque.endswith(b'~>'):
                bloque = base64.a85decode(bloque[:-2])
            try:
                partes.append(zlib.decompress(bloque))
            except zlib.error:
                partes.append(bloque)
        return b''.join(partes).decode('latin-1')

    def test_pdf_shows_device_type_and_peripherals(self):
        texto = self.pdf_text()
        self.assertIn('Device type', texto)
        self.assertIn('Laptop', texto)
        self.assertIn('Peripherals', texto)
        self.assertIn('DELL P2217H', texto)
        self.assertIn('MON-77', texto)
        self.assertIn('Logitech', texto)

    def test_pdf_without_peripherals_shows_empty_message(self):
        ComputerAssetDetail.objects.filter(asset=self.asset).update(peripherals=[], device_type=None)
        self.assertIn('No peripherals detected', self.pdf_text())

    def set_disks_and_macs(self):
        ComputerAssetDetail.objects.filter(asset=self.asset).update(
            disks=[{'model': 'NVMe SSD', 'size_gb': 1024}, {'model': 'USB Disk', 'size_gb': None}, 'Old disk'],
            mac_addresses=['00:11:22:33:44:55', 'AA:BB:CC:DD:EE:FF'],
        )

    def test_detail_shows_disks_and_macs_as_text(self):
        self.set_disks_and_macs()
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertContains(response, 'NVMe SSD (1024 GB)')
        self.assertContains(response, 'USB Disk')
        self.assertContains(response, 'Old disk')
        self.assertContains(response, '00:11:22:33:44:55, AA:BB:CC:DD:EE:FF')
        self.assertNotContains(response, 'size_gb')
        self.assertNotContains(response, '[&#x27;00:11')

    def test_pdf_shows_disks_and_macs_as_text(self):
        self.set_disks_and_macs()
        texto = self.pdf_text()
        self.assertIn('NVMe SSD \\(1024 GB\\)', texto)
        self.assertIn('00:11:22:33:44:55, AA:BB:CC:DD:EE:FF', texto)
        self.assertNotIn('size_gb', texto)


class BrandModelScriptTests(SimpleTestCase):
    def test_scripts_send_brand_and_model(self):
        scripts = {
            'self-scan': self_scan_script.build_scan_script('http://x/assets/api/self-scan/', 'abc_123', 7),
            'capture': capture_script.build_capture_script('http://x/assets/api/capture/'),
            'register': register_scan_script.build_register_script('http://x/assets/api/register-scan/', 'abc_123'),
        }
        for nombre, script in scripts.items():
            cuerpo = script.decode('ascii')
            with self.subTest(nombre):
                self.assertIn('brand = "$($cs.Manufacturer)".Trim()', cuerpo)
                self.assertIn('model = Read-Model $cs', cuerpo)
                self.assertIn('Win32_ComputerSystemProduct', cuerpo)

    def test_register_script_version_is_bumped(self):
        self.assertEqual(register_scan_script.AGENT_VERSION, 'register-scan-1.1')
