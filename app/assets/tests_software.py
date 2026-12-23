from datetime import date

from django.contrib.auth.models import AnonymousUser, User
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from assets import capture_script, permissions, selectors, self_scan_script, services
from assets.models import (
    Asset,
    AssetAssignment,
    AssetAuditLog,
    AssetCategory,
    AssetVersion,
    ComputerAssetDetail,
    ComputerSoftware,
    Warehouse,
)
from assets.tests import reset_seeded_catalogs
from workOrder.models import Employee, Locations


class ComputerSoftwareModelTests(TestCase):
    def setUp(self):
        reset_seeded_catalogs()
        categoria = AssetCategory.objects.create(
            code='soft-computer',
            name='Software Computer',
            kind='computer',
        )
        bodega = Warehouse.objects.create(
            code='soft-central',
            name='Software Central',
            warehouse_type='central',
            is_central=True,
        )
        self.asset = Asset.objects.create(
            category=categoria,
            name='Laptop',
            serial_number='SN-SOFT-1',
            current_warehouse=bodega,
        )

    def _software(self, name, **extra):
        valores = {
            'asset': self.asset,
            'name': name,
            'captured_at': timezone.now(),
            'capture_source': 'agent',
        }
        valores.update(extra)
        return ComputerSoftware.objects.create(**valores)

    def test_stores_program_fields(self):
        programa = self._software(
            'Microsoft Office',
            version='16.0.1',
            publisher='Microsoft Corporation',
            install_date=date(2026, 3, 1),
        )
        programa.refresh_from_db()
        self.assertEqual(programa.version, '16.0.1')
        self.assertEqual(programa.publisher, 'Microsoft Corporation')
        self.assertEqual(programa.install_date, date(2026, 3, 1))
        self.assertEqual(str(programa), 'Microsoft Office 16.0.1')

    def test_version_and_publisher_are_optional(self):
        programa = self._software('7-Zip')
        self.assertIsNone(programa.version)
        self.assertIsNone(programa.install_date)
        self.assertEqual(str(programa), '7-Zip')

    def test_lists_programs_by_name(self):
        self._software('Zoom')
        self._software('Adobe Reader')
        nombres = list(self.asset.software_items.values_list('name', flat=True))
        self.assertEqual(nombres, ['Adobe Reader', 'Zoom'])

    def test_deleting_asset_deletes_its_software(self):
        self._software('Zoom')
        self.asset.delete()
        self.assertFalse(ComputerSoftware.objects.exists())


SIN_SOFTWARE = object()


class SoftwareCaptureFixtures:
    def setUp(self):
        reset_seeded_catalogs()
        self.location = Locations.objects.create(LocationID=9301, name='Software Office')
        self.admin_user = User.objects.create_user(username='soft-admin', password='test')
        Employee.objects.create(
            employeeID=9301,
            first_name='Soft',
            last_name='Admin',
            Location=self.location,
            user=self.admin_user,
            is_admin=True,
        )
        self.user = User.objects.create_user(username='soft-user', password='test')
        self.employee = Employee.objects.create(
            employeeID=9302,
            first_name='Soft',
            last_name='User',
            Location=self.location,
            user=self.user,
        )
        categoria = AssetCategory.objects.create(code='soft-cap-computer', name='Computers', kind='computer')
        bodega = Warehouse.objects.create(
            code='soft-cap-central',
            name='Central',
            warehouse_type='central',
            is_central=True,
        )
        self.asset = Asset.objects.create(
            category=categoria,
            name='Laptop',
            serial_number='SN-SOFT-CAP',
            inventory_number='INV-SOFT-1',
            status='assigned',
            current_warehouse=bodega,
        )
        self.assignment = AssetAssignment.objects.create(
            asset=self.asset,
            employee=self.employee,
            location=self.location,
            assigned_at=timezone.now(),
        )
        self.device, _token = services.issue_capture_device(
            self.admin_user,
            'IT workstation',
            'it-workstation-soft',
            created_by=self.admin_user,
        )

    def payload(self, **overrides):
        valores = {
            'asset_id': self.asset.pk,
            'serial_number': 'SN-SOFT-CAP',
            'hostname': 'WC-SOFT-01',
            'os_name': 'Windows 11 Pro',
            'agent_version': 'it-capture-1.1',
            'captured_at': '2026-12-20T10:00:00Z',
        }
        valores.update(overrides)
        return valores

    def capture(self, software=SIN_SOFTWARE, **overrides):
        payload = self.payload(**overrides)
        if software is not SIN_SOFTWARE:
            payload['software'] = software
        return services.capture_asset(self.device, payload)

    def nombres(self):
        return list(self.asset.software_items.values_list('name', flat=True))


class SoftwareCaptureServiceTests(SoftwareCaptureFixtures, TestCase):
    def test_capture_stores_installed_software(self):
        self.capture([
            {'name': 'Zoom', 'version': '5.17.1', 'publisher': 'Zoom Video', 'install_date': '20260315'},
            {'name': 'Microsoft Office', 'version': '16.0', 'publisher': 'Microsoft', 'install_date': '2026-01-02'},
        ])
        programas = list(ComputerSoftware.objects.filter(asset=self.asset))
        self.assertEqual([p.name for p in programas], ['Microsoft Office', 'Zoom'])
        zoom = programas[1]
        self.assertEqual(zoom.version, '5.17.1')
        self.assertEqual(zoom.publisher, 'Zoom Video')
        self.assertEqual(zoom.install_date, date(2026, 3, 15))
        self.assertEqual(zoom.capture_source, 'agent')
        self.assertEqual(zoom.captured_at.isoformat(), '2026-12-20T10:00:00+00:00')
        self.assertEqual(programas[0].install_date, date(2026, 1, 2))

    def test_capture_cleans_messy_entries(self):
        self.capture([
            {'name': '  Zoom  ', 'version': ' 5.1 '},
            {'name': 'zoom', 'version': '5.1'},
            {'name': ''},
            {'version': '1.0'},
            'not an object',
            {'name': 'Bad Date', 'install_date': '2026-13-45'},
            {'name': 'X' * 400, 'version': '9' * 150, 'publisher': 'P' * 400},
            {'name': 'Nested', 'version': ['1']},
        ])
        programas = {p.name: p for p in ComputerSoftware.objects.filter(asset=self.asset)}
        self.assertEqual(len(programas), 4)
        self.assertEqual(programas['Zoom'].version, '5.1')
        self.assertIsNone(programas['Bad Date'].install_date)
        self.assertIsNone(programas['Nested'].version)
        largo = programas['X' * 255]
        self.assertEqual(len(largo.version), 100)
        self.assertEqual(len(largo.publisher), 255)

    def test_capture_replaces_previous_list(self):
        self.capture([{'name': 'Zoom'}, {'name': 'Skype'}])
        self.capture([{'name': 'Zoom'}, {'name': 'Teams'}])
        self.assertEqual(self.nombres(), ['Teams', 'Zoom'])

    def test_capture_without_software_keeps_previous_list(self):
        self.capture([{'name': 'Zoom'}])
        self.capture()
        self.capture(None)
        self.assertEqual(self.nombres(), ['Zoom'])

    def test_capture_with_empty_list_clears_software(self):
        self.capture([{'name': 'Zoom'}])
        self.capture([])
        self.assertEqual(self.nombres(), [])

    def test_capture_rejects_software_that_is_not_a_list(self):
        with self.assertRaises(services.AssetValidationError):
            self.capture({'name': 'Zoom'})
        self.assertFalse(ComputerSoftware.objects.exists())

    def test_capture_rejects_too_many_programs(self):
        self.capture([{'name': 'Zoom'}])
        demasiados = [{'name': f'App {numero}'} for numero in range(services.SOFTWARE_MAX_ITEMS + 1)]
        with self.assertRaises(services.AssetValidationError):
            self.capture(demasiados)
        self.assertEqual(self.nombres(), ['Zoom'])

    def test_capture_history_keeps_only_a_summary(self):
        self.capture([{'name': 'Zoom', 'version': '5.1'}, {'name': 'Skype'}])
        _asset, _created, resultado = self.capture([{'name': 'Zoom', 'version': '5.2'}, {'name': 'Teams'}])
        self.assertIn('software', resultado['updated_fields'])
        detalle = ComputerAssetDetail.objects.get(asset=self.asset)
        self.assertNotIn('software', detalle.raw_payload)
        version = AssetVersion.objects.filter(asset=self.asset).latest('version_number')
        self.assertEqual(
            version.changed_fields['software'],
            {
                'count': 2,
                'added_count': 2,
                'removed_count': 2,
                'added': ['Teams', 'Zoom 5.2'],
                'removed': ['Skype', 'Zoom 5.1'],
            },
        )
        auditoria = AssetAuditLog.objects.filter(action='agent_capture').latest('id')
        self.assertEqual(auditoria.before['software_count'], 2)
        self.assertEqual(auditoria.after['software']['count'], 2)

    def test_capture_summary_caps_listed_changes(self):
        muchos = [{'name': f'App {numero:03d}'} for numero in range(80)]
        self.capture(muchos)
        version = AssetVersion.objects.filter(asset=self.asset).latest('version_number')
        resumen = version.changed_fields['software']
        self.assertEqual(resumen['added_count'], 80)
        self.assertEqual(len(resumen['added']), services.SOFTWARE_SUMMARY_LIMIT)

    def test_unchanged_software_is_not_reported_as_updated(self):
        self.capture([{'name': 'Zoom'}])
        _asset, _created, resultado = self.capture([{'name': 'Zoom'}])
        self.assertNotIn('software', resultado['updated_fields'])

    def test_capture_without_software_has_no_software_summary(self):
        self.capture()
        version = AssetVersion.objects.filter(asset=self.asset).latest('version_number')
        self.assertNotIn('software', version.changed_fields)


class SoftwareSelfScanServiceTests(SoftwareCaptureFixtures, TestCase):
    def test_self_scan_stores_software(self):
        _ticket, token = services.issue_scan_ticket(self.user, self.assignment)
        _asset, resultado = services.self_scan_capture(
            token,
            self.payload(software=[{'name': 'Zoom', 'version': '5.1'}]),
        )
        programa = ComputerSoftware.objects.get(asset=self.asset)
        self.assertEqual(programa.name, 'Zoom')
        self.assertEqual(programa.capture_source, 'self_scan')
        self.assertIn('software', resultado['updated_fields'])
        detalle = ComputerAssetDetail.objects.get(asset=self.asset)
        self.assertNotIn('software', detalle.raw_payload)
        version = AssetVersion.objects.filter(asset=self.asset).latest('version_number')
        self.assertEqual(version.changed_fields['software']['count'], 1)

    def test_rejected_self_scan_keeps_previous_software(self):
        self.capture([{'name': 'Zoom'}])
        _ticket, token = services.issue_scan_ticket(self.user, self.assignment)
        with self.assertRaises(services.SelfScanError):
            services.self_scan_capture(
                token,
                self.payload(serial_number='OTHER-SN', software=[{'name': 'Teams'}]),
            )
        self.assertEqual(self.nombres(), ['Zoom'])


class SoftwareVisibilityTests(SoftwareCaptureFixtures, TestCase):
    def setUp(self):
        super().setUp()
        self.capture([
            {'name': 'Zoom', 'version': '5.1', 'publisher': 'Zoom Video'},
            {'name': 'Adobe Reader', 'version': '24.0', 'publisher': 'Adobe Inc.'},
            {'name': 'Microsoft Teams', 'version': '1.6', 'publisher': 'Microsoft Corporation'},
        ])

    def _usuario(self, username, employee_id, **roles):
        usuario = User.objects.create_user(username=username, password='test')
        Employee.objects.create(
            employeeID=employee_id,
            first_name='Soft',
            last_name=username,
            Location=self.location,
            user=usuario,
            **roles,
        )
        return usuario

    def _nombres_visibles(self, user, search=None):
        return list(
            selectors.software_for_asset(user, self.asset, search=search).values_list('name', flat=True)
        )

    def test_admin_can_view_software(self):
        self.assertTrue(permissions.can_view_software(self.admin_user, self.asset))
        self.assertEqual(
            self._nombres_visibles(self.admin_user),
            ['Adobe Reader', 'Microsoft Teams', 'Zoom'],
        )

    def test_read_only_admin_can_view_software(self):
        lector = self._usuario('soft-reader', 9303, is_admin=True, is_read_only=True)
        self.assertTrue(permissions.can_view_software(lector, self.asset))
        self.assertEqual(len(self._nombres_visibles(lector)), 3)

    def test_super_admin_can_view_software(self):
        super_admin = self._usuario('soft-super', 9304, is_superAdmin=True)
        self.assertTrue(permissions.can_view_software(super_admin, self.asset))

    def test_employee_with_active_assignment_can_view_software(self):
        self.assertTrue(permissions.can_view_software(self.user, self.asset))
        self.assertEqual(len(self._nombres_visibles(self.user)), 3)

    def test_employee_with_returned_assignment_cannot_view_software(self):
        self.assignment.returned_at = timezone.now()
        self.assignment.save(update_fields=['returned_at'])
        self.assertFalse(permissions.can_view_software(self.user, self.asset))
        self.assertEqual(self._nombres_visibles(self.user), [])

    def test_other_employee_cannot_view_software(self):
        otro = self._usuario('soft-other', 9305)
        self.assertFalse(permissions.can_view_software(otro, self.asset))
        self.assertEqual(self._nombres_visibles(otro), [])

    def test_manager_of_same_location_cannot_view_software(self):
        manager = self._usuario('soft-manager', 9306, is_manager=True)
        self.assertFalse(permissions.can_view_software(manager, self.asset))
        self.assertEqual(self._nombres_visibles(manager), [])

    def test_supervisor_of_same_location_cannot_view_software(self):
        supervisor = self._usuario('soft-supervisor', 9307, is_supervisor=True)
        self.assertFalse(permissions.can_view_software(supervisor, self.asset))

    def test_manager_with_own_active_assignment_can_view_software(self):
        manager = self._usuario('soft-manager-own', 9308, is_manager=True)
        self.assignment.returned_at = timezone.now()
        self.assignment.save(update_fields=['returned_at'])
        AssetAssignment.objects.create(
            asset=self.asset,
            employee=Employee.objects.get(user=manager),
            location=self.location,
            assigned_at=timezone.now(),
        )
        self.assertTrue(permissions.can_view_software(manager, self.asset))

    def test_inactive_employee_cannot_view_software(self):
        Employee.objects.filter(user=self.user).update(is_active=False)
        self.assertFalse(permissions.can_view_software(self.user, self.asset))

    def test_anonymous_user_cannot_view_software(self):
        self.assertFalse(permissions.can_view_software(AnonymousUser(), self.asset))
        self.assertEqual(self._nombres_visibles(AnonymousUser()), [])

    def test_search_filters_by_name_version_or_publisher(self):
        self.assertEqual(self._nombres_visibles(self.admin_user, search='zoom'), ['Zoom'])
        self.assertEqual(self._nombres_visibles(self.admin_user, search='24.0'), ['Adobe Reader'])
        self.assertEqual(
            self._nombres_visibles(self.admin_user, search='microsoft corp'),
            ['Microsoft Teams'],
        )
        self.assertEqual(
            self._nombres_visibles(self.admin_user, search='  '),
            ['Adobe Reader', 'Microsoft Teams', 'Zoom'],
        )
        self.assertEqual(self._nombres_visibles(self.admin_user, search='nothing'), [])

    def test_selector_only_returns_software_of_the_given_asset(self):
        otro_equipo = Asset.objects.create(
            category=self.asset.category,
            name='Desktop',
            serial_number='SN-SOFT-OTHER',
            current_warehouse=self.asset.current_warehouse,
        )
        ComputerSoftware.objects.create(
            asset=otro_equipo,
            name='Zoom Other',
            capture_source='agent',
            captured_at=timezone.now(),
        )
        self.assertNotIn('Zoom Other', self._nombres_visibles(self.admin_user))


class SoftwareTabViewTests(SoftwareCaptureFixtures, TestCase):
    def setUp(self):
        super().setUp()
        self.capture([
            {'name': f'Program {numero:02d}', 'version': f'{numero}.0', 'publisher': 'Contoso'}
            for numero in range(1, 13)
        ])
        self.url = reverse('assets:asset_detail', args=[self.asset.pk])

    def _abrir(self, user, **params):
        self.client.force_login(user)
        return self.client.get(self.url, params)

    def _nombres_en_pagina(self, response):
        return [programa.name for programa in response.context['software']]

    def test_admin_sees_software_tab_with_first_ten_programs(self):
        response = self._abrir(self.admin_user)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['can_view_software'])
        self.assertContains(response, 'id="software-tab"')
        self.assertEqual(response.context['software_total'], 12)
        self.assertEqual(
            self._nombres_en_pagina(response),
            [f'Program {numero:02d}' for numero in range(1, 11)],
        )
        self.assertContains(response, 'Program 10')

    def test_second_page_shows_remaining_programs_and_opens_tab(self):
        response = self._abrir(self.admin_user, software_page=2)
        self.assertEqual(self._nombres_en_pagina(response), ['Program 11', 'Program 12'])
        self.assertTrue(response.context['software_active'])
        self.assertFalse(response.context['technical_active'])
        self.assertFalse(response.context['history_active'])

    def test_search_filters_programs_and_opens_tab(self):
        response = self._abrir(self.admin_user, software_q='12.0', tab='software')
        self.assertEqual(self._nombres_en_pagina(response), ['Program 12'])
        self.assertEqual(response.context['software_search'], '12.0')
        self.assertEqual(response.context['software_total'], 12)
        self.assertTrue(response.context['software_active'])

    def test_search_without_matches_shows_empty_message(self):
        response = self._abrir(self.admin_user, software_q='nothing', tab='software')
        self.assertEqual(self._nombres_en_pagina(response), [])
        self.assertContains(response, 'No programs match')

    def test_tab_is_not_active_by_default(self):
        response = self._abrir(self.admin_user)
        self.assertFalse(response.context['software_active'])

    def test_assigned_employee_sees_software_tab(self):
        response = self._abrir(self.user)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="software-tab"')
        self.assertEqual(len(self._nombres_en_pagina(response)), 10)

    def test_manager_of_same_location_does_not_see_software(self):
        manager = User.objects.create_user(username='soft-tab-manager', password='test')
        Employee.objects.create(
            employeeID=9310,
            first_name='Soft',
            last_name='Manager',
            Location=self.location,
            user=manager,
            is_manager=True,
        )
        response = self._abrir(manager, tab='software')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['can_view_software'])
        self.assertFalse(response.context['software_active'])
        self.assertNotContains(response, 'id="software-tab"')
        self.assertNotContains(response, 'Program 01')

    def test_visible_changed_fields_hides_software_without_permission(self):
        cambios = {'hostname': 'WC-SOFT-01', 'software': {'added': ['Program 01']}}
        self.assertEqual(
            selectors.visible_changed_fields(cambios, can_view_software=False),
            {'hostname': 'WC-SOFT-01'},
        )
        self.assertEqual(selectors.visible_changed_fields(cambios, can_view_software=True), cambios)
        self.assertEqual(selectors.visible_changed_fields(None, can_view_software=False), {})

    def test_admin_history_keeps_software_summary(self):
        response = self._abrir(self.admin_user, versions_page=1)
        cambios = [version.visible_changes for version in response.context['versions']]
        self.assertTrue(any('software' in cambio for cambio in cambios))

    def test_non_computer_asset_has_no_software_tab(self):
        categoria = AssetCategory.objects.create(code='soft-tab-furniture', name='Furniture', kind='furniture')
        mueble = Asset.objects.create(
            category=categoria,
            name='Desk',
            serial_number='SN-SOFT-DESK',
            current_warehouse=self.asset.current_warehouse,
        )
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('assets:asset_detail', args=[mueble.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['can_view_software'])
        self.assertNotContains(response, 'id="software-tab"')


class SoftwareScriptTests(SimpleTestCase):
    def scripts(self):
        return {
            'self-scan': self_scan_script.build_scan_script('http://x/assets/api/self-scan/', 'abc_123', 7),
            'capture': capture_script.build_capture_script('http://x/assets/api/capture/'),
        }

    def test_scripts_read_installed_software_from_registry(self):
        for nombre, script in self.scripts().items():
            cuerpo = script.decode('ascii')
            with self.subTest(nombre):
                self.assertIn('function Read-Software {', cuerpo)
                self.assertIn('HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*', cuerpo)
                self.assertIn('HKLM:\\SOFTWARE\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*', cuerpo)
                self.assertIn('HKCU:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*', cuerpo)
                self.assertIn('SystemComponent', cuerpo)
                self.assertIn('ParentKeyName', cuerpo)
                self.assertIn('software = Read-Software', cuerpo)
                self.assertIn('Installed programs:', cuerpo)
                self.assertNotIn('Win32_Product', cuerpo)

    def test_agent_versions_are_bumped(self):
        self.assertEqual(self_scan_script.AGENT_VERSION, 'self-scan-1.2')
        self.assertEqual(capture_script.CAPTURE_AGENT_VERSION, 'it-capture-1.2')
