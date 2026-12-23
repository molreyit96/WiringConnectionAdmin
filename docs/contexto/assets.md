# Inventario de activos (`assets`)

> Generado a partir del código de la rama feature/asset-inventory (commit 909a582), 2026-12-16. El código prevalece si hay diferencias.

## Propósito

Inventario de la empresa: activos con número de serie (computadores, tablets, periféricos, mobiliario), uniformes como unidades individuales, vehículos y consumibles de instalación controlados por lote y proveedor. Cubre catálogos (categorías, bodegas, proveedores, materiales), el ciclo de vida del activo (alta, edición, foto, ficha técnica, movimientos entre bodegas, descontinuación y baja), asignaciones a empleados (asignar, devolver, reasignar y la pantalla My Assets), la captura técnica por un agente Windows externo, el permiso de costo y la auditoría. Las rutas se montan en `/assets/` ([app/app/urls.py:215](../../app/app/urls.py#L215)), con `app_name='assets'` ([app/assets/urls.py:5](../../app/assets/urls.py#L5)). La interfaz está en inglés.

## Arquitectura del módulo

| Capa | Archivo | Responsabilidad |
|---|---|---|
| Permisos | [app/assets/permissions.py:7](../../app/assets/permissions.py#L7) | Resuelve el `Employee` activo del usuario (`get_employee`) y los predicados `can_*`. No usa grupos de Django. |
| Lecturas | [app/assets/selectors.py:53](../../app/assets/selectors.py#L53) | Querysets filtrados por rol y localización. Sin permiso de costo se aplica `defer()` a los campos de costo ([app/assets/selectors.py:57](../../app/assets/selectors.py#L57), [app/assets/selectors.py:564](../../app/assets/selectors.py#L564)). |
| Mutaciones | [app/assets/services.py:325](../../app/assets/services.py#L325) | Cada servicio recibe `(user, ..., request=None)`, valida permisos con `_assert_*`, usa `transaction.atomic`, escribe `AssetAuditLog` con `write_audit` ([app/assets/services.py:81](../../app/assets/services.py#L81)) y crea `AssetVersion` ([app/assets/services.py:287](../../app/assets/services.py#L287)) y `WarehouseMovement` ([app/assets/services.py:299](../../app/assets/services.py#L299)) cuando aplica. |
| Errores | [app/assets/services.py:44](../../app/assets/services.py#L44) | `AssetServiceError`, `AssetValidationError` y `AssetPermissionDenied`. `_deny` audita con `action='denied'` y lanza la excepción ([app/assets/services.py:109](../../app/assets/services.py#L109)). |
| Vistas | [app/assets/views.py:72](../../app/assets/views.py#L72) | Vistas de función. Cada una comprueba el permiso con `PermissionDenied` (403) antes de llamar al servicio, y muestra en el formulario los errores `AssetServiceError`. |
| Formularios | [app/assets/forms.py:22](../../app/assets/forms.py#L22) | Quitan los campos de costo cuando `can_manage_cost=False` ([app/assets/forms.py:125](../../app/assets/forms.py#L125)) y limitan las localizaciones, proyectos y empleados del manager a su localización, incluidos los vinculados por `employeeLocation` ([employees_for_location](../../app/assets/selectors.py#L369)). Los filtros **Employee** y **Location** de Reports aplican el mismo límite a todo perfil no admin ([filter_employees_and_locations](../../app/assets/selectors.py#L377)). En consumo y devolución de material, el servicio rechaza y audita como `denied` un empleado que no sea de la localización del manager. |
| Reportes | [app/assets/reports.py:48](../../app/assets/reports.py#L48) | CSV, Excel (xlwt) y PDF (reportlab) de activos y consumibles, más el PDF de la ficha técnica ([app/assets/reports.py:505](../../app/assets/reports.py#L505)). |
| Correos | [app/assets/notifications.py:29](../../app/assets/notifications.py#L29) | Avisos de P-17 por Brevo (`utils.email`): traslado a quien tenía el equipo, aviso de escaneo y disputa a los admins, resolución a ambas personas. Se envían con `transaction.on_commit`; si Brevo falla, solo queda en el log. |
| Scripts | [capture_script.py](../../app/assets/capture_script.py), [self_scan_script.py](../../app/assets/self_scan_script.py), [register_scan_script.py](../../app/assets/register_scan_script.py#L151) | Archivos `.cmd` (batch más PowerShell) del agente de TI, del autoescaneo (P-15) y del alta por escaneo (P-17). Comparten `Read-Computer`. |
| Admin Django | [app/assets/admin.py:1](../../app/assets/admin.py#L1) | No registra ningún modelo. |
| Migraciones | [app/assets/migrations/0001_initial.py:13](../../app/assets/migrations/0001_initial.py#L13) | Depende de `workOrder.0117_employee_is_asset_cost_manager`. `0002` añade `ConsumableMovement.direction` como campo nullable ([app/assets/migrations/0002_consumablemovement_direction.py:13](../../app/assets/migrations/0002_consumablemovement_direction.py#L13)). `0003_seed_catalogs` siembra los catálogos base: 7 categorías (`COMPUTER`, `TABLET`, `PERIPHERAL`, `FURNITURE`, `UNIFORM`, `VEHICLE`, `OTHER`) y las bodegas `CENTRAL` y `DISCONTINUED` (hija de la central). Usa `get_or_create` por `code`, no pisa ediciones y, si ya hay una central activa, la reutiliza en lugar de crear `CENTRAL` ([app/assets/migrations/0003_seed_catalogs.py:15](../../app/assets/migrations/0003_seed_catalogs.py#L15)). |
| Datos UAT | [app/assets/management/commands/seed_assets_uat.py:311](../../app/assets/management/commands/seed_assets_uat.py#L311) | Seed idempotente con datos de prueba (no catálogos productivos). Reutiliza la bodega central activa si existe; solo crea `UAT-CENTRAL` cuando no hay ninguna. Sin `--confirm` no escribe nada ([app/assets/management/commands/seed_assets_uat.py:333](../../app/assets/management/commands/seed_assets_uat.py#L333)). |
| Tests | [app/assets/tests.py:39](../../app/assets/tests.py#L39) | 473 tests en 8 archivos (conteo del 2026-12-23): `tests.py` (10 clases, 185: modelos, servicios, vistas, reportes, captura, uniformes, vehículos y consumibles), [tests_self_scan.py](../../app/assets/tests_self_scan.py) (66, P-15), [tests_software.py](../../app/assets/tests_software.py) (42, P-18), [tests_register_scan.py](../../app/assets/tests_register_scan.py) (134, P-17 bloques 1 a 5), [tests_inventory_code.py](../../app/assets/tests_inventory_code.py) (22, P17-6), [tests_brand_model.py](../../app/assets/tests_brand_model.py) (17), [tests_catalog_seed.py](../../app/assets/tests_catalog_seed.py) (4) y [tests_uat_seed.py](../../app/assets/tests_uat_seed.py) (3). Cada `setUp` de `tests.py` llama a `reset_seeded_catalogs()` para no depender de los catálogos sembrados. |

Templates en `app/templates/assets/`. El layout base es [base_assets.html](../../app/templates/assets/base_assets.html), que también define los estilos comunes del módulo: tablas `assets-table` (fechas con `assets-table-date`), cuadros de resumen `assets-kpi`, línea de contexto `assets-page-lead` e insignias de estado `assets-status-<status>` y la paginación está en [_pagination.html](../../app/templates/assets/_pagination.html). Los formularios pintan sus campos con [_form_fields.html](../../app/templates/assets/_form_fields.html): etiqueta, campo, ayuda y errores debajo de cada campo; los errores generales van una sola vez en el recuadro rojo de cada plantilla. El menú lateral está en [app/templates/partials/sidebar.html:56](../../app/templates/partials/sidebar.html#L56) y solo controla lo que se ve (ver Roles). Qué submenú queda abierto lo decide `asset_nav.group`, según el mapa de rutas `MENU_GROUPS` de [context_processors.py](../../app/assets/context_processors.py#L5); una pantalla nueva debe agregarse a su grupo.

## Pantallas

Abreviaturas de rol, calculadas en servidor con permissions.py:
- **Admin**: `can_manage_assets` ([app/assets/permissions.py:60](../../app/assets/permissions.py#L60)). Súper admin, admin o `is_staff`, siempre que no sea read-only.
- **Asig**: `can_assign_assets` ([app/assets/permissions.py:64](../../app/assets/permissions.py#L64)). Admin o manager, sin read-only.
- **Ver**: `can_view_assets` ([app/assets/permissions.py:68](../../app/assets/permissions.py#L68)). Cualquier `Employee` activo, o staff.
- **Rep**: `can_view_reports` ([app/assets/permissions.py:73](../../app/assets/permissions.py#L73)). Admin, manager o supervisor, también en read-only. El alcance es el de los listados y el costo nunca aparece para read-only, porque `can_view_cost` lo excluye.
- **CV**: `can_view_consumables` ([app/assets/permissions.py:114](../../app/assets/permissions.py#L114)). Admin, manager o supervisor; aquí read-only no excluye.
- **CO**: `can_operate_consumables` ([app/assets/permissions.py:118](../../app/assets/permissions.py#L118)). Admin o manager, sin read-only.
- **Cat**: `can_manage_catalog` ([app/assets/permissions.py:56](../../app/assets/permissions.py#L56)). Igual que Admin.

Todas las vistas, salvo `api_capture`, `api_self_scan` y `api_register_scan`, llevan `@login_required(login_url='/home/')`.

### Dashboard, categorías y bodegas

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/` | [dashboard](../../app/assets/views.py#L83) | `dashboard.html` | GET | Ver |
| `/assets/categories/` | [category_list](../../app/assets/views.py#L110) | `category_list.html` | GET | Admin |
| `/assets/categories/new/` | [category_create](../../app/assets/views.py#L120) | `category_form.html` | GET, POST | Admin |
| `/assets/categories/<id>/edit/` | [category_update](../../app/assets/views.py#L136) | `category_form.html` | GET, POST | Admin |
| `/assets/categories/<id>/toggle/` | [category_toggle](../../app/assets/views.py#L155) | (redirect) | POST | Admin |
| `/assets/warehouses/` | [warehouse_list](../../app/assets/views.py#L167) | `warehouse_list.html` | GET | Admin |
| `/assets/warehouses/new/` | [warehouse_create](../../app/assets/views.py#L177) | `warehouse_form.html` | GET, POST | Admin |
| `/assets/warehouses/<id>/edit/` | [warehouse_update](../../app/assets/views.py#L193) | `warehouse_form.html` | GET, POST | Admin |
| `/assets/warehouses/<id>/toggle/` | [warehouse_toggle](../../app/assets/views.py#L212) | (redirect) | POST | Admin |

Cada cuadro de resumen del dashboard enlaza a la lista que da su número ([dashboard_counts](../../app/assets/selectors.py#L408)): Assets, Available y Assigned abren el listado de activos sin filtro o con `?status=available`/`assigned`; Discontinued / retired usa `?status=discontinued_retired`, la opción combinada del filtro de estado ([asset_list_for_user](../../app/assets/selectors.py#L98)); Active assignments abre `/assets/assignments/` y Pending returns `?scope=pending`.

Otros elementos del dashboard:

- **Alcance**: la línea de descripción dice qué datos se ven según el rol: todas las localizaciones (admin), la localización del manager o supervisor más el stock disponible en bodegas centrales, o solo las asignaciones activas del usuario ([dashboard_scope_label](../../app/assets/selectors.py#L344)).
- **Borradores por revisar**: si quien puede gestionar activos tiene borradores del agente de captura pendientes, aparece un aviso con enlace a `?review=pending` ([views.py:97](../../app/assets/views.py#L97)).
- **Pending returns**: muestra la fecha de baja del empleado y los días transcurridos, ordenado de la baja más antigua a la más reciente; las fechas no válidas van al final ([dashboard_pending_returns](../../app/assets/selectors.py#L331)).

### Activos

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/assets/` | [asset_list](../../app/assets/views.py#L224) | `asset_list.html` | GET | Ver, con alcance por selector |
| `/assets/assets/new/` | [asset_create](../../app/assets/views.py#L272) | `asset_form.html` | GET, POST | Admin; los campos de costo solo aparecen con `can_view_cost` |
| `/assets/assets/<id>/` | [asset_detail](../../app/assets/views.py#L329) | `asset_detail.html` | GET; POST guarda la ficha técnica | GET: Ver si `can_view_asset`. POST: Admin, solo en computador o tablet ([app/assets/views.py:293](../../app/assets/views.py#L293)) |
| `/assets/assets/<id>/edit/` | [asset_update](../../app/assets/views.py#L295) | `asset_form.html` | GET, POST | Admin |
| `/assets/assets/<id>/photo/` | [asset_photo_add](../../app/assets/views.py#L590) | `asset_photo_form.html` | GET, POST | Admin |
| `/assets/assets/<id>/technical/pdf/` | [asset_technical_pdf](../../app/assets/views.py#L574) | (PDF) | GET | Ver si `can_view_asset`; solo computador o tablet |
| `/assets/assets/<id>/move/` | [asset_move](../../app/assets/views.py#L614) | `asset_move_form.html` | GET, POST | Admin |
| `/assets/assets/<id>/discontinue/` | [asset_discontinue](../../app/assets/views.py#L639) | `asset_move_form.html` | GET, POST | Admin |
| `/assets/assets/<id>/scan-alert/review/` | [asset_scan_alert_review](../../app/assets/views.py#L461) | (redirect) | POST | Admin. "Mark reviewed" del aviso de escaneo (P-17) |
| `/assets/assets/<id>/inventory-code/` | [asset_inventory_code](../../app/assets/views.py#L475) | (redirect) | POST | `can_assign_inventory_code`: admin, o manager con el equipo asignado en su localización exacta (P-17) |
| `/assets/transfers/<id>/resolve/` | [transfer_resolve](../../app/assets/views.py#L548) | `transfer_resolve.html` | GET, POST | Admin. Resuelve una disputa de traslado (P-17) |
| `/assets/inventory-code/settings/` | [inventory_code_settings](../../app/assets/views.py#L521) | `inventory_code_settings.html` | GET, POST | Solo `is_superAdmin` sin read-only ([can_configure_inventory_code](../../app/assets/permissions.py#L133)); enlace "Inventory Codes" en Setup |

Pestaña **Software** del detalle (P-18):
- Aparece en computadores y tablets, entre Technical y History, solo si `can_view_software` lo permite ([views.py:381](../../app/assets/views.py#L381)).
- Muestra el total de programas, la fecha y el origen de la última captura, un buscador `software_q` (nombre, versión o fabricante, sin distinguir mayúsculas) y una tabla Name, Version, Publisher e Installed de 10 filas por página (`software_page`). Lee con [software_for_asset](../../app/assets/selectors.py#L428), que devuelve un queryset vacío sin permiso.
- Se abre con `software_page`, `software_q` o `tab=software`, y cede ante Technical y History.
- History y el PDF técnico muestran `changed_fields` a través de [visible_changed_fields](../../app/assets/selectors.py#L442), que quita la clave `software` a quien no puede ver el software ([reports.py:692](../../app/assets/reports.py#L692)). Lo guardado no cambia.

### Asignaciones y My Assets

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/assets/<id>/assign/` | [assign_asset](../../app/assets/views.py#L664) | `assignment_form.html` | GET, POST | Asig, y además `can_view_asset` |
| `/assets/assignments/` (`?scope=active\|history\|pending`) | [assignment_list](../../app/assets/views.py#L698) | `assignment_list.html` | GET | Ver, con alcance por selector |
| `/assets/assignments/<id>/return/` | [assignment_return](../../app/assets/views.py#L731) | `return_form.html` | GET, POST | Asig, y además `can_access_location` |
| `/assets/assignments/<id>/reassign/` | [assignment_reassign](../../app/assets/views.py#L765) | `assignment_form.html` | GET, POST | Asig, y además `can_access_location` |
| `/assets/my-assets/` | [my_assets](../../app/assets/views.py#L798) | `my_assets.html` | GET | Cualquier usuario autenticado; sin `Employee` la lista sale vacía. Muestra la columna "Technical sheet" con el autoescaneo si `ASSETS_SELF_SCAN_ENABLED` está activo |
| `/assets/my-assets/<assignment_id>/scan/` | [my_asset_scan](../../app/assets/views.py#L876) | (descarga `scan-<asset_id>.cmd`) | POST, con CSRF | Empleado dueño de la asignación activa de un computador o tablet (`can_self_scan`) |
| `/assets/my-assets/scan-status/<ticket_id>/` | [my_asset_scan_status](../../app/assets/views.py#L909) | (JSON) | GET | Solo el dueño del ticket; 404 para cualquier otro |
| `/assets/my-assets/scan-status/<ticket_id>/cancel/` | [my_asset_scan_cancel](../../app/assets/views.py#L919) | (JSON o redirect) | POST, con CSRF | Solo el dueño del ticket, y solo si sigue pendiente |
| `/assets/assignments/<id>/location/` | [assignment_location](../../app/assets/views.py#L499) | (redirect) | POST | Admin. Completa la ubicación pendiente (P-17) |
| `/assets/my-assets/register-scan/` | [my_asset_register_scan](../../app/assets/views.py#L895) | (descarga `register-scan.cmd`) | POST, con CSRF | Cualquier `Employee` activo con `ASSETS_SELF_SCAN_ENABLED` (P-17); exige `ownership_confirmed` |
| `/assets/my-assets/scan-status/<ticket_id>/confirm/` | [my_asset_scan_confirm](../../app/assets/views.py#L937) | (JSON) | POST, con CSRF | Solo el dueño de un ticket `register` que espera confirmación |
| `/assets/my-assets/transfers/<id>/dispute/` | [my_asset_transfer_dispute](../../app/assets/views.py#L953) | (redirect) | POST, con CSRF | Solo quien tenía el equipo, dentro de los 7 días |

### Uniformes y vehículos

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/uniforms/` | [uniform_list](../../app/assets/views.py#L1294) | `uniform_list.html` | GET | Ver |
| `/assets/uniforms/new/` | [uniform_create](../../app/assets/views.py#L1323) | `asset_form.html` | GET, POST | Admin |
| `/assets/uniforms/assignments/<id>/replace/` | [uniform_replace](../../app/assets/views.py#L1350) | `uniform_replace_form.html` | GET, POST | Asig, y además `can_access_location` |
| `/assets/vehicles/` (`?due=<días>`) | [vehicle_list](../../app/assets/views.py#L1395) | `vehicle_list.html` | GET | Ver |
| `/assets/vehicles/new/` | [vehicle_create](../../app/assets/views.py#L1431) | `asset_form.html` | GET, POST | Admin |
| `/assets/vehicles/<id>/sheet/` | [vehicle_update](../../app/assets/views.py#L1475) | `asset_form.html` | GET, POST | Admin |
| `/assets/vehicles/<id>/assign/` | [vehicle_assign](../../app/assets/views.py#L1505) | `assignment_form.html` | GET, POST | Asig, y además `can_view_asset` |
| `/assets/vehicles/assignments/<id>/return/` | [vehicle_return](../../app/assets/views.py#L1546) | `return_form.html` | GET, POST | Asig, y además `can_access_location` |

### Proveedores y consumibles

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/providers/` | [provider_list](../../app/assets/views.py#L1627) | `provider_list.html` | GET | Cat |
| `/assets/providers/new/` | [provider_create](../../app/assets/views.py#L1637) | `provider_form.html` | GET, POST | Cat |
| `/assets/providers/<id>/edit/` | [provider_update](../../app/assets/views.py#L1653) | `provider_form.html` | GET, POST | Cat |
| `/assets/providers/<id>/toggle/` | [provider_toggle](../../app/assets/views.py#L1672) | (redirect) | POST | Cat |
| `/assets/consumables/materials/` | [consumable_material_list](../../app/assets/views.py#L1684) | `consumable_material_list.html` | GET | Cat |
| `/assets/consumables/materials/new/` | [consumable_material_create](../../app/assets/views.py#L1697) | `consumable_material_form.html` | GET, POST | Cat |
| `/assets/consumables/materials/<id>/edit/` | [consumable_material_update](../../app/assets/views.py#L1717) | `consumable_material_form.html` | GET, POST | Cat |
| `/assets/consumables/materials/<id>/toggle/` | [consumable_material_toggle](../../app/assets/views.py#L1741) | (redirect) | POST | Cat |
| `/assets/consumables/` | [consumable_lot_list](../../app/assets/views.py#L1764) | `consumable_lot_list.html` | GET | CV |
| `/assets/consumables/lots/<id>/` | [consumable_lot_detail](../../app/assets/views.py#L1793) | `consumable_lot_detail.html` | GET | CV, con alcance por selector |
| `/assets/consumables/receive/` | [consumable_receive](../../app/assets/views.py#L1820) | `consumable_operation_form.html` | GET, POST | CO |
| `/assets/consumables/lots/<id>/consume/` | [consumable_consume](../../app/assets/views.py#L1860) | `consumable_operation_form.html` | GET, POST | CO, con alcance por selector |
| `/assets/consumables/lots/<id>/return/` | [consumable_return](../../app/assets/views.py#L1894) | `consumable_operation_form.html` | GET, POST | CO, con alcance por selector |
| `/assets/consumables/lots/<id>/adjust/` | [consumable_adjust](../../app/assets/views.py#L1928) | `consumable_operation_form.html` | GET, POST | CO, con alcance por selector |
| `/assets/consumables/reconciliation/` | [consumable_reconciliation](../../app/assets/views.py#L2008) | `consumable_reconciliation.html` | GET | CV |
| `/assets/consumables/report/` | [consumable_report](../../app/assets/views.py#L1983) | `consumable_report.html` | GET | CV |
| `/assets/consumables/lots/export/` (`/excel/`, `/pdf/`) | [consumable_lot_export](../../app/assets/views.py#L2048), [excel](../../app/assets/views.py#L1711), [pdf](../../app/assets/views.py#L1723) | (CSV, XLS o PDF) | GET | CV |
| `/assets/consumables/report/export/` (`/excel/`, `/pdf/`) | [consumable_report_export](../../app/assets/views.py#L2084), [excel](../../app/assets/views.py#L1746), [pdf](../../app/assets/views.py#L1757) | (CSV, XLS o PDF) | GET | CV |

### Reportes, captura y costo

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/reports/` | [report_list](../../app/assets/views.py#L1058) | `report_list.html` | GET | Rep |
| `/assets/reports/export/` (`/excel/`, `/pdf/`) | [report_export](../../app/assets/views.py#L1079), [excel](../../app/assets/views.py#L764), [pdf](../../app/assets/views.py#L777) | (CSV, XLS o PDF) | GET | Rep |
| `/assets/api/capture/` | [api_capture](../../app/assets/views.py#L1125) | (JSON) | POST, sin CSRF | Token Bearer de `CaptureDevice`, sin sesión |
| `/assets/api/self-scan/` | [api_self_scan](../../app/assets/views.py#L971) | (JSON) | POST, sin CSRF | Ticket Bearer de `CaptureTicket` (autoescaneo), sin sesión |
| `/assets/api/register-scan/` | [api_register_scan](../../app/assets/views.py#L993) | (JSON) | POST, sin CSRF | Ticket Bearer `register` (P-17), sin sesión |
| `/assets/capture-devices/` | [capture_device_list](../../app/assets/views.py#L1202) | `capture_device_list.html` | GET; POST emite un token | Admin |
| `/assets/capture-devices/script/` | [capture_script_download](../../app/assets/views.py#L1269) | (descarga `capture-agent.cmd`) | GET | Admin |
| `/assets/capture-devices/<id>/revoke/` | [capture_device_revoke](../../app/assets/views.py#L1282) | (redirect) | POST | Admin |
| `/assets/capture-devices/<id>/renew/` | [capture_device_renew](../../app/assets/views.py#L1247) | `capture_device_list.html` (muestra el token nuevo una vez) | POST | Admin |
| `/assets/cost-managers/` | [cost_manager_list](../../app/assets/views.py#L1017) | `cost_manager_list.html` | GET | Admin; el botón solo aparece con [can_grant_cost](../../app/assets/permissions.py#L47) y nunca en la fila propia |
| `/assets/cost-managers/<id>/toggle/` | [cost_manager_toggle](../../app/assets/views.py#L1031) | (redirect) | POST | Superadmin o admin con permiso de costo; nunca sobre sí mismo ([set_cost_manager](../../app/assets/services.py#L1058)). El intento rechazado se audita como `denied`. |

En total hay 77 rutas ([app/assets/urls.py:8](../../app/assets/urls.py#L8) a [app/assets/urls.py:84](../../app/assets/urls.py#L84)).

## Modelos

Todos están en `app/assets/models.py`.

| Modelo | Definición | Campos clave | Notas |
|---|---|---|---|
| `AssetCategory` | [models.py:169](../../app/assets/models.py#L169) | `code` único, `kind` (computer, tablet, peripheral, furniture, uniform, vehicle, other), `requires_serial`, `requires_inventory_number`, `requires_technical_sheet` | `kind` decide qué ficha se usa. `requires_technical_sheet` no se valida en ningún servicio. |
| `Warehouse` | [models.py:188](../../app/assets/models.py#L188) | `code` único, `warehouse_type` (central, secondary, discontinued), `parent` (FK a sí misma), `is_central` | `uniq_active_central_warehouse`: una sola bodega central activa ([models.py:207](../../app/assets/models.py#L207)). No se relaciona con `Locations`. |
| `Asset` | [models.py:218](../../app/assets/models.py#L218) | `category` y `current_warehouse` (PROTECT), `serial_number`, `inventory_number`, `status` (available, assigned, discontinued, retired, maintenance), `needs_review` (equipo sin número de inventario creado por el agente o por el escaneo de P-17; filtro `?review=pending` del listado y aviso de Capture devices, que solo cuentan borradores activos que no estén retirados ni descontinuados: [_pending_review](../../app/assets/selectors.py#L148)), campos de costo `acquisition_cost`, `purchase_date`, `supplier`, `replacement_cost`, `cost_updated_*` | Serial e inventario son únicos cuando no están vacíos ([models.py:284](../../app/assets/models.py#L284), [models.py:289](../../app/assets/models.py#L289)). Los costos deben ser ≥ 0 ([models.py:294](../../app/assets/models.py#L294)). `scan_alert` (P-17, [models.py:234](../../app/assets/models.py#L234)): `retired`, `discontinued`, `maintenance` o `inactive` cuando el escaneo asignó un equipo en ese estado; se borra con "Mark reviewed". |
| `AssetPhoto` | [models.py:308](../../app/assets/models.py#L308) | `image` en `assets/photos/`, `is_primary` | Una sola foto principal por activo ([models.py:324](../../app/assets/models.py#L324)). |
| `ComputerAssetDetail` | [models.py:335](../../app/assets/models.py#L335) | Relación 1:1 con `Asset` (CASCADE), OS, CPU, RAM, `disks` y `mac_addresses` (JSON), `capture_source`, `captured_at`, `received_at`, `raw_payload` | Se crea vacía al dar de alta un computador o tablet ([services.py:496](../../app/assets/services.py#L496)). Desde P-18, `raw_payload` no guarda la lista de software. P-17 agrega `device_type` (chasis) y `peripherals` (JSON con monitores y periféricos; no se crean como activos) ([models.py:352](../../app/assets/models.py#L352)). La ficha de solo lectura y el PDF muestran discos y MAC como texto con `disk_labels()` y `mac_addresses_text()`; el formulario del administrador edita el JSON. |
| `ComputerSoftware` | [models.py:382](../../app/assets/models.py#L382) | `asset` (CASCADE, `related_name='software_items'`), `name`, `version`, `publisher`, `install_date`, `capture_source`, `captured_at` | Software instalado (P-18), migración `0008`. Índices en (asset, name) y name. Cada captura reemplaza la lista completa del equipo. |
| `VehicleDetail` | [models.py:406](../../app/assets/models.py#L406) | `license_plate` y `vin` únicos ([models.py:412](../../app/assets/models.py#L412)), `mileage`, `soat_*`, `technomechanical_*`, `insurance_*` | Sin adjuntos de documentos. |
| `UniformDetail` | [models.py:444](../../app/assets/models.py#L444) | `uniform_code` único ([models.py:450](../../app/assets/models.py#L450)), `garment_type`, `size`, `lot_code`, `replaces_uniform` (FK a sí misma) | Cada prenda es un `Asset`. |
| `AssetVersion` | [models.py:470](../../app/assets/models.py#L470) | `version_number`, `snapshot`, `changed_fields`, `source` (manual, agent, upgrade, import) | `version_number` es único por activo ([models.py:491](../../app/assets/models.py#L491)). El snapshot no incluye costos ([services.py:175](../../app/assets/services.py#L175)). |
| `AssetAssignment` | [models.py:504](../../app/assets/models.py#L504) | `asset`, `employee` y `location` (PROTECT; nullable desde P-17, vacía es "pendiente de ubicación", [models.py:511](../../app/assets/models.py#L511)), `assigned_at`, `returned_at`, `return_reason`, `final_status` | Una sola asignación activa por activo, es decir con `returned_at` nulo ([models.py:545](../../app/assets/models.py#L545)). |
| `WarehouseMovement` | [models.py:561](../../app/assets/models.py#L561) | `from_warehouse`, `to_warehouse`, `movement_type` (entry, exit, transfer, discontinuation, retirement, return), `reason` | Kardex del activo. |
| `Provider` | [models.py:603](../../app/assets/models.py#L603) | `code` único, `vendor` y `subcontractor` opcionales (SET_NULL) | Proveedor de consumibles. |
| `ConsumableMaterial` | [models.py:632](../../app/assets/models.py#L632) | `code` único, `unit_of_measure`, `ownership` (company, third_party), `minimum_stock` | `minimum_stock` ≥ 0 ([models.py:649](../../app/assets/models.py#L649)). |
| `ConsumableLot` | [models.py:659](../../app/assets/models.py#L659) | `material`, `lot_code`, `warehouse`, `provider`, `project` (FK `workOrder`, SET_NULL), `quantity_received`, `quantity_on_hand`, `unit_cost` | Único por (material, lote, bodega, proveedor) ([models.py:698](../../app/assets/models.py#L698)). Las cantidades deben ser ≥ 0 ([models.py:702](../../app/assets/models.py#L702)). |
| `ConsumableMovement` | [models.py:716](../../app/assets/models.py#L716) | `movement_type` (receipt, consumption, return, adjustment), `direction` (increase, decrease, nullable), `quantity`, `employee`, `project`, `provider` | `quantity` > 0 ([models.py:772](../../app/assets/models.py#L772)). |
| `CaptureDevice` | [models.py:786](../../app/assets/models.py#L786) | `user` (PROTECT), `device_identifier` único, `token_hash` único (SHA-256), `is_active`, `last_seen_at`, `revoked_at`, `expires_at` (nulo = sin vencimiento; [is_expired](../../app/assets/models.py#L811)) | El token en claro no se guarda. |
| `CaptureTicket` | [models.py:815](../../app/assets/models.py#L815) | `user`, `purpose` (`self_scan` o `register`, P-17), `asset` y `assignment` (PROTECT; opcionales en `register`), `token_hash` único, `expires_at`, `used_at`, `pending_payload` (captura en espera de confirmar el traslado), `result` (pending, captured, rejected, expired, cancelled, awaiting_confirmation; `superseded` solo histórico), `result_code`, `result_detail`, `created_ip` | Ticket de un solo uso del autoescaneo (P-15) y del alta por escaneo (P-17). El `CheckConstraint` exige activo y asignación solo en `self_scan` ([models.py:859](../../app/assets/models.py#L859)). Índice (user, created_at). |
| `AssetAuditLog` | [models.py:969](../../app/assets/models.py#L969) | `entity_type`, `entity_id` (texto), `action`, `before` y `after` (JSON), `reason`, `user`, `capture_device`, `capture_ticket`, `ip_address`, `user_agent` | Índices en (entity_type, entity_id), created_at y user ([models.py:1002](../../app/assets/models.py#L1002)). Las categorías se auditan con `entity_type='asset'` ([services.py:332](../../app/assets/services.py#L332)). |
| `AssetTransfer` | [models.py:876](../../app/assets/models.py#L876) | `asset`, `from_assignment`, `to_assignment` (PROTECT), `ticket` (SET_NULL), `transferred_at`, `status` (completed, disputed, confirmed, reverted, closed), datos de disputa y de resolución | Traslado por escaneo (P-17). Se crea solo al confirmar. Detalle en F0 `02` §7.5. |
| `InventoryCodeSettings` | [models.py:937](../../app/assets/models.py#L937) | `enabled`, `prefix`, `number_length`, `next_number`, `updated_*` | Registro único (`pk=1`, `load()`) para generar el código de inventario (P-17). |

Modelos externos que se usan: `Employee`, `Locations`, `employeeLocation`, `vendor`, `subcontractor` y `workOrder` ([models.py:7](../../app/assets/models.py#L7)). El flag `Employee.is_asset_cost_manager` está en [app/workOrder/models.py:74](../../app/workOrder/models.py#L74).

## Roles con acceso

Base de cálculo:
- `get_employee` devuelve el `Employee` activo enlazado al usuario ([permissions.py:7](../../app/assets/permissions.py#L7)).
- `is_admin` es súper admin, admin o **`User.is_staff`**, aunque el usuario no tenga `Employee` ([permissions.py:17](../../app/assets/permissions.py#L17)).

| Acción (servidor) | Súper admin / Admin | Admin read-only | Manager | Supervisor | Empleado sin flags | Staff sin Employee |
|---|---|---|---|---|---|---|
| Ver dashboard, activos, uniformes, vehículos y asignaciones | Todo | Todo | Asignados en su `Location` y disponibles en la bodega central | Igual que manager | Solo sus asignaciones activas ([selectors.py:84](../../app/assets/selectors.py#L84)) | Todo |
| Catálogos, alta, edición, movimientos, descontinuación, fotos y ficha técnica | Sí | No | No | No | No | Sí |
| Asignar, devolver, reasignar y reponer uniforme | Sí | No | Solo en su `Location` exacta y desde la bodega central ([services.py:781](../../app/assets/services.py#L781), [services.py:795](../../app/assets/services.py#L795)) | No | No | Sí |
| Devolver como descontinuado o retirado | Sí | No | No ([services.py:877](../../app/assets/services.py#L877)) | No | No | Sí |
| Ver y editar costo (`can_view_cost`) | Solo con `is_asset_cost_manager` ([permissions.py:37](../../app/assets/permissions.py#L37)) | No | No | No | No | No, porque exige `Employee` |
| Otorgar el flag de costo | Sí, cualquier admin, también a sí mismo ([services.py:1058](../../app/assets/services.py#L1058)) | No | No | No | No | Sí |
| Ver consumibles | Todo | Todo | Lotes cuyo proyecto está en su `Location` ([selectors.py:550](../../app/assets/selectors.py#L550)) | Igual que manager | No | Todo |
| Operar consumibles (recepción, consumo, devolución, ajuste) | Sí | No | Solo en proyectos de su `Location` ([services.py:3755](../../app/assets/services.py#L3755)) | No | No | Sí |
| Proveedores y materiales | Sí | No | No | No | No | Sí |
| Reportes y exportaciones de activos | Todo, con costo si tiene el flag | No ([permissions.py:73](../../app/assets/permissions.py#L73)) | Su alcance, sin costo | Su alcance, sin costo | No | Todo, sin costo |
| Dispositivos de captura y cost managers | Sí | No | No | No | No | Sí |
| My Assets | Propias | Propias | Propias | Propias | Propias | Lista vacía |
| Ver el software instalado de un computador o tablet (P-18) | Todo ([permissions.py:77](../../app/assets/permissions.py#L77)) | Todo | Solo los que tiene asignados hoy | Solo los que tiene asignados hoy | Solo los que tiene asignados hoy | Todo |
| Autoescanear su computador o tablet asignado (P-15) | Solo los propios | Solo los propios | Solo los propios | Solo los propios | Solo los propios | No, porque exige `Employee` ([permissions.py:122](../../app/assets/permissions.py#L122)) |
| Escanear un computador para darlo de alta o trasladarlo (P-17) | Sí | Sí | Sí | Sí | Sí | No, porque exige `Employee` ([views.py:822](../../app/assets/views.py#L822)) |
| Ver "Scan alerts" y "Pending location", resolver disputas, "Mark reviewed" y completar la ubicación | Sí | No | No | No | No | Sí |
| Asignar el código de inventario de un equipo sin número (P-17) | Sí | No | Solo equipos asignados en su `Location` exacta ([permissions.py:138](../../app/assets/permissions.py#L138)) | No | No | Sí |
| Configurar el código de inventario | Solo `is_superAdmin` ([permissions.py:133](../../app/assets/permissions.py#L133)) | No | No | No | No | No |

Control en servidor y control visual:
- **Servidor**: cada vista llama a un `_require_*` o a `can_*` ([views.py:72](../../app/assets/views.py#L72), [views.py:1587](../../app/assets/views.py#L1587)), y los servicios vuelven a comprobar con `_assert_*`. Un manager queda restringido aunque también sea admin, porque los servicios evalúan `is_manager` sin excluir a los admins ([services.py:781](../../app/assets/services.py#L781)).
- **Visual**: el sidebar muestra u oculta los enlaces de inventario con `asset_nav`, que calcula el context processor [asset_nav](../../app/assets/context_processors.py#L54) con los mismos predicados que protegen cada vista (`can_manage_assets`, `can_manage_catalog`, `can_view_consumables`, `can_view_reports`). Un admin read-only solo ve lo que puede abrir ([sidebar.html:70](../../app/templates/partials/sidebar.html#L70)). Los botones de los templates dependen de `can_manage`, `can_assign` y `can_view_cost`, que calcula la vista.
- **Costo**: los formularios quitan los campos de costo. Los selectores los difieren con `defer()` y los templates y reportes los muestran solo con `can_view_cost` ([reports.py:124](../../app/assets/reports.py#L124), [asset_detail.html:161](../../app/templates/assets/asset_detail.html#L161)).

## Reglas de negocio

### Categorías y bodegas
- El código de categoría y el de bodega son únicos; un `IntegrityError` se traduce en un mensaje ([services.py:341](../../app/assets/services.py#L341)).
- Una bodega no puede ser su propio padre ([services.py:410](../../app/assets/services.py#L410)).
- No se puede desactivar una bodega que todavía tiene activos activos ([services.py:412](../../app/assets/services.py#L412)).
- Hay una sola bodega central activa (constraint en [models.py:207](../../app/assets/models.py#L207)).

### Activos
- Todo activo nuevo nace `available` en la bodega central ([services.py:454](../../app/assets/services.py#L454)). El formulario repite esta validación ([forms.py:180](../../app/assets/forms.py#L180)).
- La categoría y la bodega deben estar activas. El serial y el número de inventario son obligatorios cuando la categoría lo exige ([services.py:275](../../app/assets/services.py#L275)).
- Al crear un activo se registran un movimiento `entry`, la versión 1 y una auditoría `create` ([services.py:494](../../app/assets/services.py#L494)).
- Si un usuario sin `can_view_cost` envía costos, se audita la denegación y se lanza un error ([services.py:462](../../app/assets/services.py#L462), [services.py:532](../../app/assets/services.py#L532)).
- Todo cambio de costo genera una auditoría adicional `cost/cost_change` ([services.py:618](../../app/assets/services.py#L618)).
- Cambiar la bodega desde el formulario de edición requiere que el activo no tenga una asignación activa. Genera un movimiento `transfer` ([services.py:553](../../app/assets/services.py#L553)).
- La foto principal se reemplaza: al marcar una nueva, la anterior se desmarca ([services.py:650](../../app/assets/services.py#L650)).
- Para mover un activo hace falta un motivo, un destino distinto al actual y que no tenga asignación activa ([services.py:673](../../app/assets/services.py#L673)).
  - `discontinuation` y `retirement` solo pueden ir a una bodega de tipo `discontinued`, y ningún otro tipo de movimiento puede ir a una de ellas ([services.py:226](../../app/assets/services.py#L226)).
  - `return` deja el activo en `available` ([services.py:702](../../app/assets/services.py#L702)).
- Un activo que ya está descontinuado o retirado no puede volver a descontinuarse ni retirarse ([services.py:683](../../app/assets/services.py#L683)).
- La ficha técnica manual solo aplica a computador o tablet. Crea una versión y una auditoría únicamente si algo cambió ([services.py:3118](../../app/assets/services.py#L3118)).

### Asignaciones
- Solo se asignan activos activos y `available` que no tengan otra asignación activa. La comprobación se hace con `select_for_update` ([services.py:807](../../app/assets/services.py#L807)).
- La localización debe estar activa. Por defecto es `Employee.Location`, y también se acepta una de `employeeLocation` ([services.py:257](../../app/assets/services.py#L257)).
- El empleado debe estar activo ([services.py:779](../../app/assets/services.py#L779)).
- Al asignar, el activo pasa a `assigned` y se registra un movimiento `exit` desde su bodega ([services.py:826](../../app/assets/services.py#L826)).
- Para devolver hace falta un motivo. `returned_at` no puede ser anterior a `assigned_at` ([services.py:252](../../app/assets/services.py#L252)).
  - El estado final puede ser available, maintenance, discontinued o retired.
  - Descontinuar o retirar en la devolución exige ser admin y una bodega de tipo `discontinued` ([services.py:240](../../app/assets/services.py#L240)).
- La reasignación cierra la asignación activa con `final_status='assigned'` y crea la nueva en la misma transacción ([services.py:1021](../../app/assets/services.py#L1021)). No genera `WarehouseMovement`.
- "Pending returns" lista asignaciones activas de empleados inactivos. `termination_date` es texto y se interpreta con varios formatos; si no se puede leer se muestra "No valid date" ([selectors.py:34](../../app/assets/selectors.py#L34), [views.py:715](../../app/assets/views.py#L715)).

### Uniformes
- Una prenda es un `Asset` de categoría `uniform` con `UniformDetail`. Exige código, tipo, talla y lote ([services.py:3212](../../app/assets/services.py#L3212)).
- La reposición devuelve la prenda anterior como `available` en su bodega y asigna la nueva al mismo empleado y localización. Enlaza `replaces_uniform` y audita la acción `replacement` ([services.py:3306](../../app/assets/services.py#L3306), [services.py:3355](../../app/assets/services.py#L3355)).

### Vehículos
- Placa y VIN son obligatorios, se guardan en mayúsculas y son únicos ([services.py:3401](../../app/assets/services.py#L3401)).
- El kilometraje nunca puede bajar: ni al editar, ni al asignar (kilometraje inicial), ni al devolver (kilometraje final) ([services.py:3496](../../app/assets/services.py#L3496), [services.py:3564](../../app/assets/services.py#L3564), [services.py:3620](../../app/assets/services.py#L3620)).
- Alertas de documentos (SOAT, revisión tecnomecánica, seguro):
  - Estado `expired` si ya venció, `due` si vence en 30 días o menos, `ok` en otro caso ([selectors.py:511](../../app/assets/selectors.py#L511)).
  - El listado se puede filtrar con `?due=N` ([selectors.py:497](../../app/assets/selectors.py#L497)).

### Consumibles
- La recepción suma al lote existente (material, lote, bodega, proveedor) o crea uno nuevo ([services.py:3945](../../app/assets/services.py#L3945)).
  - Un lote que ya tiene proyecto no acepta un proyecto distinto ([services.py:3995](../../app/assets/services.py#L3995)).
  - Si se informa `unit_cost`, sobrescribe el costo del lote ([services.py:4005](../../app/assets/services.py#L4005)).
  - Para un manager el proyecto es obligatorio ([services.py:3959](../../app/assets/services.py#L3959)).
- El consumo exige proyecto, que debe ser el mismo del lote si este tiene uno, y un empleado responsable activo. No puede superar el saldo ([services.py:4068](../../app/assets/services.py#L4068), [services.py:4082](../../app/assets/services.py#L4082)).
- La devolución suma al saldo del lote ([services.py:4160](../../app/assets/services.py#L4160)). No puede superar lo consumido de ese lote en ese proyecto menos lo ya devuelto; si ni la devolución ni el lote tienen proyecto, el tope es el del lote completo ([_returnable_quantity](../../app/assets/services.py#L4114)).
- El ajuste exige dirección y motivo. Un ajuste `decrease` no puede superar el saldo ([services.py:4217](../../app/assets/services.py#L4217)).
- Todas las operaciones de saldo bloquean el lote con `select_for_update(of=('self',))` y auditan el lote con su estado antes y después.
- La conciliación calcula: esperado = recepciones + devoluciones + ajustes de aumento − consumos − ajustes de disminución, y lo compara con `quantity_on_hand` ([views.py:2015](../../app/assets/views.py#L2015), [selectors.py:606](../../app/assets/selectors.py#L606)).
- El stock bajo se define como `quantity_on_hand` ≤ `material.minimum_stock` ([selectors.py:591](../../app/assets/selectors.py#L591)).

### Costo y auditoría
- `set_cost_manager` solo acepta como destino a un admin o súper admin activo y no read-only ([services.py:1078](../../app/assets/services.py#L1078)).
- La auditoría guarda la IP: toma `X-Forwarded-For` si viene, y si no `REMOTE_ADDR`. También guarda el user agent ([services.py:70](../../app/assets/services.py#L70)).

## Endpoint de captura

`POST /assets/api/capture/`, sin CSRF y solo por POST ([views.py:1123](../../app/assets/views.py#L1123)).

- **Autenticación**: cabecera `Authorization: Bearer <token>` ([views.py:1115](../../app/assets/views.py#L1115)).
  - El token se busca por su SHA-256 ([services.py:1137](../../app/assets/services.py#L1137)) entre dispositivos activos, no revocados, no vencidos ([services.py:1522](../../app/assets/services.py#L1522)) y con usuario activo. Cada uso actualiza `last_seen_at` ([services.py:1514](../../app/assets/services.py#L1514)).
  - Los tokens se emiten desde `/assets/capture-devices/` con `secrets.token_urlsafe(32)` y se muestran una sola vez ([services.py:1397](../../app/assets/services.py#L1397)).
- **Revocación**: el botón **Revoke** de la lista pide confirmación en el navegador antes de enviar el POST ([capture_device_list.html:105](../../app/templates/assets/capture_device_list.html#L105)).
- **Renovación**: un dispositivo vencido o revocado se renueva desde la lista con **Renew token** ([renew_capture_device](../../app/assets/services.py#L1445)): genera un token nuevo con el vencimiento elegido, reactiva el dispositivo, invalida el token anterior y audita `update` con el motivo `Capture device token renewed`. Así se conserva el `device_identifier`, que es único. El seed de UAT usa el mismo servicio para rotar su token.
- **Script de TI**: `/assets/capture-devices/script/` descarga `capture-agent.cmd`, generado por [build_capture_script](../../app/assets/capture_script.py#L75) con la URL del endpoint. No lleva el token: lo pide al ejecutarse (`Read-Host -AsSecureString`), junto con el `asset_id` opcional. Comparte la lectura del equipo (`READ_COMPUTER_LINES`) con el script de autoescaneo ([self_scan_script.py](../../app/assets/self_scan_script.py#L18)), incluida la del software (P-18) y la marca y el modelo del equipo. Versiones: `it-capture-1.2` y `self-scan-1.2` (el alta por escaneo usa `register-scan-1.1`). La marca y el modelo solo llenan `Asset.brand` y `Asset.model` si están vacíos; los valores genéricos se descartan. La ficha técnica y su PDF (`write_asset_technical_pdf` en `reports.py`) muestran además el tipo de equipo y la tabla de periféricos que envía el alta por escaneo.
- **Lectura del software en Windows**: `Read-Software` recorre las claves `Uninstall` de HKLM (64 y 32 bits) y HKCU. Descarta componentes del sistema (`SystemComponent`), entradas hijas (`ParentKeyName`), parches (`ReleaseType` Update, Hotfix o Security Update) y duplicados de nombre y versión. No usa `Win32_Product`. Si falla, devuelve `null` y el servidor conserva la lista anterior.
- **Cuerpo**: `Content-Type: application/json` y un objeto JSON.
  - Campos permitidos: `asset_id`, `serial_number`, `hostname`, `os_name`, `os_version`, `architecture`, `processor`, `cores`, `threads`, `ram_total_mb`, `disks[]`, `gpu`, `mac_addresses[]`, `agent_version`, `captured_at` (ISO-8601) y `software[]` ([services.py:1101](../../app/assets/services.py#L1101)).
  - Se rechazan los campos prohibidos (inventario y costos) y cualquier campo desconocido ([services.py:1312](../../app/assets/services.py#L1312)). Ese rechazo se audita como `denied` ([services.py:1549](../../app/assets/services.py#L1549)).
  - Cada campo de texto tiene un largo máximo. Los enteros deben ser ≥ 0 y las listas deben ser listas.
  - **Software (P-18)** ([_capture_software](../../app/assets/services.py#L1247)): lista de objetos `name`, `version`, `publisher` e `install_date` (`AAAAMMDD` o `AAAA-MM-DD`; otro formato queda vacío). Más de 1500 programas se rechaza con 400. Los textos se recortan al largo del campo en vez de rechazar la captura; las entradas sin nombre o que no son objeto se descartan, y los duplicados de nombre y versión se ignoran sin distinguir mayúsculas.
- **Cómo se elige el activo**:
  1. Si viene `asset_id`, se usa ese activo; si no existe, error. Si el activo ya tiene un serial real, el serial detectado debe coincidir; si no, se rechaza con 400 (`serial_mismatch`, "Check the asset ID.") y se audita como `denied` ([services.py:1580](../../app/assets/services.py#L1580)). Si el activo no tiene serial real, se le registra el detectado, salvo que ya pertenezca a otro activo (`serial_in_use`) ([services.py:1589](../../app/assets/services.py#L1589)).
  2. Si no, se busca por `serial_number` sin distinguir mayúsculas ni espacios al inicio o al final. Si el serial es vacío o genérico, la captura se rechaza con 400 ("Send the asset_id of the asset to update.") y se audita como `denied`, para que dos equipos con el mismo serial genérico no se pisen ([services.py:1563](../../app/assets/services.py#L1563)).
  3. Si no hay coincidencia, se crea un activo "borrador" en la primera categoría activa de tipo computador o tablet y en la bodega central. Queda `available`, sin número de inventario y con `needs_review=True` ("Pending review"), y se registra un movimiento `entry` ([services.py:1608](../../app/assets/services.py#L1608) a [services.py:1660](../../app/assets/services.py#L1660)).
  - El activo debe ser computador o tablet ([services.py:1621](../../app/assets/services.py#L1621)).
  - Se actualiza `ComputerAssetDetail` con `capture_source='agent'` y se guarda `raw_payload`. Solo se escriben los campos técnicos que llegan con valor; los vacíos conservan el valor anterior ([services.py:1670](../../app/assets/services.py#L1670)). Se crean una `AssetVersion` con `source='agent'` y una auditoría `agent_capture` ligada al dispositivo.
  - Si llega `software`, [_replace_computer_software](../../app/assets/services.py#L1278) borra la lista anterior y guarda la nueva con el origen y la fecha de la captura; una lista vacía la deja vacía. Si el campo no llega, o el script no pudo leer el registro (envía `null`), se conserva la anterior. `AssetVersion.changed_fields.software` y el `after` de la auditoría guardan solo un resumen: `count`, `added_count`, `removed_count` y hasta 50 nombres agregados y quitados. `software` cuenta en `updated_fields` solo si hubo agregados o quitados.
- **Respuestas**:

| Código | Caso | Cuerpo |
|---|---|---|
| 201 | Se creó un activo | `asset_id`, `created: true`, `inventory_number`, `status`, `updated_fields`, `missing_fields`, `errors: []`, con `Cache-Control: no-store` ([views.py:1185](../../app/assets/views.py#L1185)) |
| 200 | Se actualizó un activo | Igual, con `created: false` |
| 401 | Token ausente, inválido o revocado | `error`, `errors` ([views.py:1136](../../app/assets/views.py#L1136)) |
| 400 | Content-Type incorrecto, JSON inválido, body que no es objeto o validación del servicio | `error`, `errors` |

## Autoescaneo del equipo asignado (P-15)

Permite que el empleado actualice la ficha técnica de su propio computador o tablet desde My Assets, sin token de administrador. Se activa con `ASSETS_SELF_SCAN_ENABLED`, encendido por defecto ([app/app/settings.py:47](../../app/app/settings.py#L47)); con `0` todos los endpoints responden 404.

- **Quién puede**: `can_self_scan` exige un `Employee` activo, una asignación activa suya, un activo `assigned` y de tipo computer o tablet ([permissions.py:122](../../app/assets/permissions.py#L122)). Incluye admins read-only. Ni siquiera un admin puede escanear equipos que no tiene asignados.
- **Emisión** ([issue_scan_ticket](../../app/assets/services.py#L1815)):
  - Límite de 10 tickets por usuario por hora ([services.py:1754](../../app/assets/services.py#L1754)).
  - Un solo ticket pendiente por usuario y activo. Mientras haya uno vigente, otro pedido se rechaza con `scan_in_progress` (409). Los pendientes vencidos pasan a `expired`. La comprobación bloquea la fila de la asignación (`select_for_update`).
  - El token es `secrets.token_urlsafe(32)`; se guarda solo su SHA-256. Vence a los 30 minutos ([services.py:1753](../../app/assets/services.py#L1753)).
  - La vista responde con el archivo `scan-<asset_id>.cmd` y las cabeceras `X-Scan-Ticket-Id`, `X-Scan-Status-Url` y `X-Scan-Cancel-Url` ([views.py:876](../../app/assets/views.py#L876)).
- **Script** ([build_scan_script](../../app/assets/self_scan_script.py#L144)): archivo híbrido batch/PowerShell en ASCII con CRLF. Lee CIM/WMI (BIOS, sistema operativo, CPU, RAM, discos, GPU, MAC) y el software instalado (`Read-Software`, P-18), y envía `POST /assets/api/self-scan/` con `Authorization: Bearer <ticket>`. Muestra en la consola el serial, el nombre del equipo y el resultado. Requiere Windows 10/11 con PowerShell 5.1.
- **Captura** ([self_scan_capture](../../app/assets/services.py#L2104)):
  1. El ticket se marca usado antes de validar, así que todo intento lo consume ([_consume_scan_ticket](../../app/assets/services.py#L1928)). Ticket inválido, vencido, usado o cancelado responde 401 con `invalid_ticket`, `ticket_expired`, `ticket_used` o `ticket_cancelled`.
  2. Validaciones en orden ([_validate_self_scan](../../app/assets/services.py#L1974)): payload (mismas reglas que la captura del agente), `asset_id` igual al del ticket, asignación todavía activa, serial registrado, serial detectado no genérico ([GENERIC_SERIALS](../../app/assets/services.py#L1580)) y serial coincidente sin distinguir mayúsculas ni espacios.
  3. Cada rechazo deja el ticket en `rejected` con su código y una auditoría `denied` fuera de la transacción, ligada al ticket. Los rechazos de serial guardan en `after.serials` el serial detectado y el registrado ([_reject_scan_ticket](../../app/assets/services.py#L1954)).
  4. Si todo es válido, actualiza solo los campos técnicos que llegan con valor, con `capture_source='self_scan'`. Crea una `AssetVersion` `self_scan` y una auditoría `self_capture`. Nunca modifica `Asset` ni la asignación. El software se reemplaza con las mismas reglas que en la captura del agente, con origen `self_scan`; un escaneo rechazado no lo toca.
- **Cancelación** ([cancel_scan_ticket](../../app/assets/services.py#L1902)): solo el dueño y solo con el ticket pendiente sin usar (409 `not_pending` en otro caso). Deja el ticket en `cancelled` con auditoría `cancel_scan_ticket`.
- **Estado** ([scan_ticket_status](../../app/assets/selectors.py#L760)): devuelve `status`, `error_code`, `message`, `updated_fields`, `serials`, `hint`, `expires_at`, `seconds_left` y `finished`. Un pendiente vencido se informa como `expired` aunque no se haya marcado todavía.
- **My Assets** ([my_assets.html](../../app/templates/assets/my_assets.html)):
  - Con un ticket pendiente, el botón queda en "Waiting for scan…" deshabilitado con "Cancel scan", también al recargar ([my_assets.html:205](../../app/templates/assets/my_assets.html#L205)).
  - Consulta el estado cada 3 segundos. Al capturar, el modal "Scan completed" redirige a los 10 segundos al detalle del activo con `?tab=technical` ([views.py:377](../../app/assets/views.py#L377)); "Stay here" o la X cancelan la redirección. Al rechazar o vencer, un modal de error muestra el motivo sin redirigir; en `serial_mismatch` compara ambos seriales.
- **Detalle del activo**: la ayuda del agente ("Get System Data / Update Data") solo la ven quienes administran activos. El usuario con el equipo asignado ve en su lugar un enlace a My Assets para usar el autoescaneo ([views.py:367](../../app/assets/views.py#L367)).

| Código | Caso |
|---|---|
| 200 | Captura correcta: `asset_id`, `updated_fields`, `missing_fields`, `errors: []`, `error_code: null` |
| 400 | `invalid_payload` (JSON inválido o campos no permitidos) o `asset_mismatch` |
| 401 | `invalid_ticket`, `ticket_expired`, `ticket_used`, `ticket_cancelled` |
| 403 | `assignment_inactive`, `serial_missing`, `serial_generic`, `serial_mismatch` (mensaje con ambos seriales, P-16) |
| 404 | `disabled` |

## Alta y traslado por escaneo (P-17)

Reglas completas en F0 `03` (RF-05 · P-17 y flujo 3.12) y contrato en F0 `02` §7.4.1 a §7.6. Usa el mismo ajuste `ASSETS_SELF_SCAN_ENABLED` que P-15.

- **Entrada**: tarjeta "Computer not in your list?" con el botón "Scan a computer" en My Assets, para todo `Employee` activo. El modal exige marcar "By scanning, you confirm that this computer is company property." y descarga `register-scan.cmd` ([issue_register_ticket](../../app/assets/services.py#L2267)). Mismas reglas de ticket que P-15 (30 minutos, 10 por hora, uno pendiente por usuario), pero el ticket no tiene activo.
- **Script** ([build_register_script](../../app/assets/register_scan_script.py#L151), `register-scan-1.1`): repite la advertencia, detecta máquina virtual, lee chasis, monitores externos y periféricos USB o Bluetooth, y envía a `POST /assets/api/register-scan/`.
- **Validación** ([_validate_register_scan](../../app/assets/services.py#L2349)): máquina virtual (`virtual_machine`), serial genérico o vacío (`serial_generic`) y tope de 3 computadores o tablets asignados ([_check_scan_limit](../../app/assets/services.py#L2251), `asset_limit`). Todo rechazo consume el ticket y se audita `denied` fuera de la transacción ([_reject_register_ticket](../../app/assets/services.py#L2175)).
- **Decisión por serial** ([_register_scan_decision](../../app/assets/services.py#L2461)):
  - No registrado: crea el activo en `COMPUTER`, bodega central, `needs_review=True`, con marca y modelo, y lo asigna (`registered`).
  - Registrado sin asignar: lo asigna (`assigned`); asignado al mismo usuario: actualiza la ficha (`updated`).
  - Asignado a otra persona: guarda la captura en `pending_payload` y deja el ticket en `awaiting_confirmation`. Nada cambia hasta "Confirm transfer" ([confirm_scan_transfer](../../app/assets/services.py#L2685), [_apply_transfer](../../app/assets/services.py#L2592)), que cierra la asignación anterior, crea la nueva y el `AssetTransfer`, y manda el correo. "Decline" o el vencimiento descartan la captura.
  - Retirado, descontinuado, en mantenimiento o inactivo: lo reactiva, lo asigna y deja `scan_alert` ([_scan_alert](../../app/assets/services.py#L2453)), con correo a los admins.
  - Serial de un activo que no es computador ni tablet: `not_a_computer`.
- **Localización** ([_scan_location](../../app/assets/services.py#L2244)): `Employee.Location` si existe y está activa; si no, la asignación queda sin localización ("Pending location"). Un manager no ve esos equipos hasta que un admin la completa ([set_assignment_location](../../app/assets/services.py#L3084)).
- **Disputa** ([dispute_transfer](../../app/assets/services.py#L2725)): en My Assets, "Transferred from you" lista los traslados y permite "Dispute transfer" con motivo durante 7 días, mientras el equipo siga con quien lo recibió (`AssetTransfer.can_be_disputed`). Los traslados `completed` cuyo equipo cambió de manos no se listan. Un admin la resuelve en `/assets/transfers/<id>/resolve/` ([resolve_transfer](../../app/assets/services.py#L2895)): "Confirm transfer" o "Revert transfer", con nota opcional; la reversión devuelve el equipo a la localización anterior. Con la disputa abierta, el escaneo no traslada ni asigna el equipo (`transfer_disputed`). Si el equipo ya no está con quien escaneó, solo se ofrece "Close dispute" (estado `closed`).
- **Avisos**: filtros "Scan alerts" y "Pending location" en "Review" del listado ([_scan_alerts](../../app/assets/selectors.py#L174), [_pending_location](../../app/assets/selectors.py#L152)), conteos en el dashboard ([views.py:100](../../app/assets/views.py#L100)) y banner con "Mark reviewed" o "Resolve dispute" en la ficha. Solo para admins.
- **Código de inventario** ([assign_inventory_code](../../app/assets/services.py#L3027)): en la ficha, "Generate inventory number" si la generación está encendida, o un campo para digitarlo. Salta los códigos en uso, quita `needs_review` y crea una `AssetVersion`. La configuración la guarda [update_inventory_code_settings](../../app/assets/services.py#L2973).
- **Correos**: destinatarios admin según [asset_manager_emails](../../app/assets/notifications.py#L29): `Employee` activos con `is_superAdmin` o `is_admin` sin read-only, más usuarios `is_staff`.

| Código | Caso |
|---|---|
| 200 | `status` `registered`, `assigned`, `updated` o `awaiting_confirmation` (con `current_holder`); `alert` si hubo aviso |
| 400 | `invalid_payload` (incluido un `asset_id` en el cuerpo) |
| 401 | `invalid_ticket` (también un ticket `self_scan`), `ticket_expired`, `ticket_used`, `ticket_cancelled` |
| 403 | `virtual_machine`, `serial_generic`, `asset_limit`, `not_a_computer` |
| 404 | `disabled` |

## Conexión con otros módulos

- **workOrder (catálogos)**: usa `Employee` (roles, `Location`, `termination_date`, `is_asset_cost_manager`), `Locations`, `employeeLocation`, `vendor` y `subcontractor`. Ver [workorder-catalogos.md](workorder-catalogos.md).
- **workOrder (órdenes)**: `ConsumableLot.project` y `ConsumableMovement.project` apuntan a `workOrder`, y el alcance del manager sale de `workOrder.Location` ([views.py:1609](../../app/assets/views.py#L1609)). Ver [workorder-ordenes.md](workorder-ordenes.md).
- **authentication**: las vistas redirigen a `/home/` si no hay sesión, y el menú está en el sidebar compartido. Ver [authentication.md](authentication.md).
- **mobile**: no hay dependencias directas en el código del módulo. Ver [mobile.md](mobile.md).
- **utils**: no usa `utils` (ni tarifas ni email). Ver [utils.md](utils.md).
- **Auth de Django**: `User` aparece en las auditorías (`created_by`, `updated_by`, `assigned_by`, etc.) y en `CaptureDevice.user`. `User.is_staff` cuenta como admin.

## Diferencias con el diseño (docs/assets-inventory)

| Diseño | Código |
|---|---|
| Todo intento denegado se registra como `denied` ([03:45](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | Las vistas devuelven 403 antes de llamar al servicio ([views.py:72](../../app/assets/views.py#L72)), así que los intentos desde la UI de usuarios sin rol no se auditan. Los `_deny` que ocurren dentro de `transaction.atomic` se revierten (ver Riesgos). |
| El flag de costo lo asigna quien administra roles, desde el formulario de empleado ([02:465](../assets-inventory/F0/02-modelo-datos.md)) | Se gestiona solo en `/assets/cost-managers/`, y puede hacerlo cualquier admin del módulo. No aparece en ningún formulario de `workOrder`. |
| Read-only/RRHH: lectura y reportes "según permiso, sin costo" ([03:31](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | Un read-only con flag de admin, manager o supervisor ve los reportes y exportaciones de su alcance, sin costo. Un read-only sin otros flags se trata como empleado común y no tiene reportes. |
| Usuario final: "solo My Assets" (F5 manual, [manual:46](../assets-inventory/F5/manual-usuario-por-rol.md)) | Cualquier `Employee` puede abrir el dashboard y los listados de activos, uniformes, vehículos y asignaciones, filtrados a sus asignaciones activas. El sidebar le muestra Assets, Uniforms y Vehicles. |
| Manager y supervisor ven "su localización exacta" ([03:12](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | Además ven todos los activos `available` de la bodega central ([selectors.py:82](../../app/assets/selectors.py#L82)). |
| Transición `discontinued` → `retired` permitida; `retired` sin salida ([02:490](../assets-inventory/F0/02-modelo-datos.md)) | `move_asset` impide retirar un activo descontinuado ([services.py:683](../../app/assets/services.py#L683)), pero un activo `retired` puede moverse con `return` y volver a `available` ([services.py:702](../../app/assets/services.py#L702)). |
| El borrador del agente se revisa antes de guardarse ([03:99](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | El borrador se guarda de inmediato como `available` en la bodega central, pero queda marcado `needs_review` y no se puede asignar hasta tener número de inventario. |
| Migración `assets.0002_seed_categories_warehouses` ([02:475](../assets-inventory/F0/02-modelo-datos.md)) | `0002` añade `direction`; las semillas de categorías y bodegas están en `0003_seed_catalogs`. Los datos de prueba viven en el comando `seed_assets_uat`. |
| El supervisor "solicita" asignaciones | No existe un flujo de solicitud. |
| Filtro por Location en el listado de activos (wireframe 5.1) y menú con Available, Discontinued y Movements | El listado filtra por categoría, estado (incluida la opción combinada Discontinued / retired), bodega y texto. El filtro por localización solo está en Reports. No hay pantalla de movimientos de activos aparte de la ficha. |
| Documentos de vehículo (P-05) | Solo metadatos y vencimientos, sin adjuntos. |
| Devolución de consumible "al proveedor" ([03:210](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | `return` aumenta el saldo del lote, es decir, se trata como reingreso. |
| Token revocado responde 401/403 (manual F5) | Responde 401. |

## Riesgos

1. **Cualquier dispositivo de captura puede modificar cualquier computador o tablet.** `capture_asset` busca el activo por `asset_id` o serial sin comprobar que esté asignado al usuario del dispositivo ([services.py:1608](../../app/assets/services.py#L1608), [services.py:1618](../../app/assets/services.py#L1618)). Con un token válido se puede sobrescribir la ficha técnica de otro equipo cuando ese activo no tiene un serial real registrado (si lo tiene, el serial debe coincidir), o crear borradores ilimitados (quedan en "Pending review") ([services.py:1645](../../app/assets/services.py#L1645)). No hay límite de peticiones y los intentos con token inválido no se auditan ([views.py:1128](../../app/assets/views.py#L1128)).
2. **Se pierden auditorías `denied`.** `_deny` escribe la auditoría y lanza la excepción. Si esto ocurre dentro de `transaction.atomic`, el rollback borra el registro:
   - en la segunda comprobación de manager de `reassign_asset` ([services.py:1007](../../app/assets/services.py#L1007));
   - en las denegaciones de `return_assignment` y `assign_asset` cuando se llaman desde `replace_uniform` ([services.py:3336](../../app/assets/services.py#L3336)), `assign_vehicle` ([services.py:3565](../../app/assets/services.py#L3565)) y `return_vehicle` ([services.py:3621](../../app/assets/services.py#L3621)).
3. **El costo se difiere, no se elimina.** `defer()` carga el campo de forma diferida cuando alguien lo accede ([selectors.py:58](../../app/assets/selectors.py#L58)). Si un template nuevo o un export olvida comprobar `can_view_cost`, el costo se filtra.
4. **Un admin que también es manager queda limitado como manager** en asignar, devolver, reasignar y consumibles ([services.py:781](../../app/assets/services.py#L781), [services.py:3741](../../app/assets/services.py#L3741)).
5. **Posible caída en `vehicle_list`.** `AssetForm` permite crear un activo de categoría `vehicle` sin `VehicleDetail` ([forms.py:142](../../app/assets/forms.py#L142)). Después, `vehicle_list` accede a `vehicle.vehicle_detail` sin protección ([views.py:1412](../../app/assets/views.py#L1412)), lo que probablemente lanza `RelatedObjectDoesNotExist` (sin confirmar en ejecución).
6. **Lotes invisibles para el manager.** Un lote sin proyecto no lo ve ningún manager o supervisor ([selectors.py:550](../../app/assets/selectors.py#L550)).
7. **Auditoría de consumibles sin IP.** Las denegaciones de consumibles no pasan `request`, así que se guardan sin IP ni user agent ([services.py:3729](../../app/assets/services.py#L3729), [services.py:4062](../../app/assets/services.py#L4062)).
8. **La IP de auditoría se puede falsear.** Se confía en `X-Forwarded-For` sin validar que venga de un proxy de confianza ([services.py:73](../../app/assets/services.py#L73)).
9. **Acceso inconsistente del empleado común.** Puede abrir la ficha de un activo que tuvo en el pasado, porque `can_view_asset` usa también asignaciones cerradas ([selectors.py:228](../../app/assets/selectors.py#L228)). Al abrirla ve movimientos, auditoría con nombres de usuario y versiones ([views.py:422](../../app/assets/views.py#L422)).
10. **Toggles sin transacción.** Los toggles de proveedor y material guardan sin `transaction.atomic` ([services.py:3847](../../app/assets/services.py#L3847)). La emisión, renovación y revocación de tokens ya verifican `can_manage_assets` en el servicio y auditan el intento denegado ([services.py:1371](../../app/assets/services.py#L1371), [services.py:1445](../../app/assets/services.py#L1445)).
11. **Riesgos del seed UAT.** Basta `--confirm` para ejecutarlo, también en producción. Crea `uat.superadmin` como superusuario ([seed_assets_uat.py:353](../../app/assets/management/commands/seed_assets_uat.py#L353)) e imprime el token de captura en stdout ([seed_assets_uat.py:945](../../app/assets/management/commands/seed_assets_uat.py#L945)).
12. **Reportes cargados enteros en memoria.** El reporte de consumibles convierte todos los movimientos en lista antes de paginar ([views.py:1971](../../app/assets/views.py#L1971)), y lo mismo hacen la conciliación ([views.py:2012](../../app/assets/views.py#L2012)) y el reporte de activos ([reports.py:125](../../app/assets/reports.py#L125)).
13. **Ajustes anteriores a la migración 0002.** `direction` es nullable. Un ajuste guardado antes de esa migración no cuenta en la conciliación y aparecería como diferencia (sin confirmar que existan datos así).
14. **Fotos posiblemente públicas.** En producción, `MEDIA_URL` es `/static/media/` ([app/app/settings.py:163](../../app/app/settings.py#L163)). Las fotos de activos podrían servirse sin autenticación (sin confirmar en la config de nginx).
15. **El ticket del autoescaneo viaja sin cifrar.** Producción no tiene HTTPS, así que el ticket va en claro en el archivo descargado y en la captura. Lo limita que es de un solo uso, vence a los 30 minutos y solo escribe la ficha técnica de ese activo con serial coincidente.
16. **La verificación por serial confía en el cliente.** El script reporta el serial; un usuario que arme el JSON a mano con el serial registrado puede escribir datos técnicos falsos, aunque solo en la ficha de su propio equipo.
17. **Hábito de ignorar SmartScreen.** El flujo pide al usuario elegir "Ejecutar de todas formas" con un `.cmd` descargado. Conviene firmar el script o distribuir un agente firmado si el autoescaneo se usa a gran escala.
18. **El software hereda los riesgos de la captura (P-18).** Los riesgos 1, 15 y 16 también aplican a la lista de software: un token de captura puede reemplazar la lista de otro equipo en los mismos casos que su ficha técnica, la lista viaja sin cifrar y un usuario puede enviar una lista falsa de su propio equipo.
19. **Nombres de programas sin filtro en la auditoría.** `AssetAuditLog.after.software` guarda hasta 50 nombres agregados y quitados. Hoy no se filtra porque la tarjeta Audit del detalle solo muestra acción, fecha, usuario, dispositivo y motivo, y ningún export incluye `before` ni `after`; una pantalla futura debe pasar por `visible_changed_fields` o un filtro equivalente.
20. **El alta por escaneo confía en lo que reporta el equipo (P-17).** La detección de máquina virtual y el serial salen del script; un JSON armado a mano con un ticket válido puede dar de alta un equipo inexistente o pedir el traslado de uno ajeno. Lo limitan el ticket de un solo uso, la confirmación explícita, el correo a quien tenía el equipo, la disputa de 7 días y la auditoría.
21. **Equipos con ubicación pendiente fuera del alcance del manager.** Hasta que un admin completa la localización, ningún manager ni supervisor ve el equipo, y el manager no le puede asignar código.
22. **Correos sin reintento.** Si Brevo falla o falta `BREVO_API_KEY`, el aviso solo queda en el log; el filtro "Scan alerts" y el dashboard siguen mostrando el caso.

## Sin confirmar

- Que `vehicle_list` falle en ejecución con vehículos sin `VehicleDetail` (riesgo 5).
- Que existan movimientos de ajuste con `direction` nulo en datos reales (riesgo 13).
- Que nginx sirva `/static/media/assets/photos/` sin autenticación (riesgo 14).
- Si hay otro agente Windows, distinto de `capture-agent.cmd`, llamando a `/assets/api/capture/` en producción.
- Si la ausencia de auditoría para denegaciones a nivel de vista es intencional (diferencia con F0 §1).
