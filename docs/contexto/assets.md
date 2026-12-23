# Inventario de activos (`assets`)

> Generado a partir del código de la rama feature/asset-inventory (commit 909a582), 2026-12-16. El código prevalece si hay diferencias.

## Propósito

Inventario de la empresa: activos con número de serie (computadores, tablets, periféricos, mobiliario), uniformes como unidades individuales, vehículos y consumibles de instalación controlados por lote y proveedor. Cubre catálogos (categorías, bodegas, proveedores, materiales), el ciclo de vida del activo (alta, edición, foto, ficha técnica, movimientos entre bodegas, descontinuación y baja), asignaciones a empleados (asignar, devolver, reasignar y la pantalla My Assets), la captura técnica por un agente Windows externo, el permiso de costo y la auditoría. Las rutas se montan en `/assets/` ([app/app/urls.py:215](../../app/app/urls.py#L215)), con `app_name='assets'` ([app/assets/urls.py:5](../../app/assets/urls.py#L5)). La interfaz está en inglés.

## Arquitectura del módulo

| Capa | Archivo | Responsabilidad |
|---|---|---|
| Permisos | [app/assets/permissions.py:7](../../app/assets/permissions.py#L7) | Resuelve el `Employee` activo del usuario (`get_employee`) y los predicados `can_*`. No usa grupos de Django. |
| Lecturas | [app/assets/selectors.py:50](../../app/assets/selectors.py#L50) | Querysets filtrados por rol y localización. Sin permiso de costo se aplica `defer()` a los campos de costo ([app/assets/selectors.py:54](../../app/assets/selectors.py#L54), [app/assets/selectors.py:410](../../app/assets/selectors.py#L410)). |
| Mutaciones | [app/assets/services.py:318](../../app/assets/services.py#L318) | Cada servicio recibe `(user, ..., request=None)`, valida permisos con `_assert_*`, usa `transaction.atomic`, escribe `AssetAuditLog` con `write_audit` ([app/assets/services.py:75](../../app/assets/services.py#L75)) y crea `AssetVersion` ([app/assets/services.py:280](../../app/assets/services.py#L280)) y `WarehouseMovement` ([app/assets/services.py:292](../../app/assets/services.py#L292)) cuando aplica. |
| Errores | [app/assets/services.py:38](../../app/assets/services.py#L38) | `AssetServiceError`, `AssetValidationError` y `AssetPermissionDenied`. `_deny` audita con `action='denied'` y lanza la excepción ([app/assets/services.py:103](../../app/assets/services.py#L103)). |
| Vistas | [app/assets/views.py:45](../../app/assets/views.py#L45) | Vistas de función. Cada una comprueba el permiso con `PermissionDenied` (403) antes de llamar al servicio, y muestra en el formulario los errores `AssetServiceError`. |
| Formularios | [app/assets/forms.py:22](../../app/assets/forms.py#L22) | Quitan los campos de costo cuando `can_manage_cost=False` ([app/assets/forms.py:125](../../app/assets/forms.py#L125)) y limitan las localizaciones, proyectos y empleados del manager a su localización, incluidos los vinculados por `employeeLocation` ([employees_for_location](../../app/assets/selectors.py#L265)). Los filtros **Employee** y **Location** de Reports aplican el mismo límite a todo perfil no admin ([filter_employees_and_locations](../../app/assets/selectors.py#L273)). En consumo y devolución de material, el servicio rechaza y audita como `denied` un empleado que no sea de la localización del manager. |
| Reportes | [app/assets/reports.py:50](../../app/assets/reports.py#L50) | CSV, Excel (xlwt) y PDF (reportlab) de activos y consumibles, más el PDF de la ficha técnica ([app/assets/reports.py:508](../../app/assets/reports.py#L508)). |
| Admin Django | [app/assets/admin.py:1](../../app/assets/admin.py#L1) | No registra ningún modelo. |
| Migraciones | [app/assets/migrations/0001_initial.py:13](../../app/assets/migrations/0001_initial.py#L13) | Depende de `workOrder.0117_employee_is_asset_cost_manager`. `0002` añade `ConsumableMovement.direction` como campo nullable ([app/assets/migrations/0002_consumablemovement_direction.py:13](../../app/assets/migrations/0002_consumablemovement_direction.py#L13)). `0003_seed_catalogs` siembra los catálogos base: 7 categorías (`COMPUTER`, `TABLET`, `PERIPHERAL`, `FURNITURE`, `UNIFORM`, `VEHICLE`, `OTHER`) y las bodegas `CENTRAL` y `DISCONTINUED` (hija de la central). Usa `get_or_create` por `code`, no pisa ediciones y, si ya hay una central activa, la reutiliza en lugar de crear `CENTRAL` ([app/assets/migrations/0003_seed_catalogs.py:15](../../app/assets/migrations/0003_seed_catalogs.py#L15)). |
| Datos UAT | [app/assets/management/commands/seed_assets_uat.py:311](../../app/assets/management/commands/seed_assets_uat.py#L311) | Seed idempotente con datos de prueba (no catálogos productivos). Reutiliza la bodega central activa si existe; solo crea `UAT-CENTRAL` cuando no hay ninguna. Sin `--confirm` no escribe nada ([app/assets/management/commands/seed_assets_uat.py:333](../../app/assets/management/commands/seed_assets_uat.py#L333)). |
| Tests | [app/assets/tests.py:39](../../app/assets/tests.py#L39) | 9 clases y 99 tests (modelos, servicios, vistas, reportes, captura, uniformes y vehículos, consumibles). [app/assets/tests_uat_seed.py:25](../../app/assets/tests_uat_seed.py#L25) tiene 2 tests más y [app/assets/tests_catalog_seed.py](../../app/assets/tests_catalog_seed.py) 4 sobre la migración de catálogos. Cada `setUp` de `tests.py` llama a `reset_seeded_catalogs()` para no depender de los catálogos sembrados. | [app/assets/tests_self_scan.py:29](../../app/assets/tests_self_scan.py#L29) cubre el autoescaneo: 4 clases y 63 tests (ajuste, modelo, servicios y vistas).

Templates en `app/templates/assets/`. El layout base es [base_assets.html](../../app/templates/assets/base_assets.html), que también define los estilos comunes del módulo: tablas `assets-table` (fechas con `assets-table-date`), cuadros de resumen `assets-kpi`, línea de contexto `assets-page-lead` e insignias de estado `assets-status-<status>` y la paginación está en [_pagination.html](../../app/templates/assets/_pagination.html). Los formularios pintan sus campos con [_form_fields.html](../../app/templates/assets/_form_fields.html): etiqueta, campo, ayuda y errores debajo de cada campo; los errores generales van una sola vez en el recuadro rojo de cada plantilla. El menú lateral está en [app/templates/partials/sidebar.html:56](../../app/templates/partials/sidebar.html#L56) y solo controla lo que se ve (ver Roles). Qué submenú queda abierto lo decide `asset_nav.group`, según el mapa de rutas `MENU_GROUPS` de [context_processors.py](../../app/assets/context_processors.py#L5); una pantalla nueva debe agregarse a su grupo.

## Pantallas

Abreviaturas de rol, calculadas en servidor con permissions.py:
- **Admin**: `can_manage_assets` ([app/assets/permissions.py:51](../../app/assets/permissions.py#L51)). Súper admin, admin o `is_staff`, siempre que no sea read-only.
- **Asig**: `can_assign_assets` ([app/assets/permissions.py:55](../../app/assets/permissions.py#L55)). Admin o manager, sin read-only.
- **Ver**: `can_view_assets` ([app/assets/permissions.py:59](../../app/assets/permissions.py#L59)). Cualquier `Employee` activo, o staff.
- **Rep**: `can_view_reports` ([app/assets/permissions.py:73](../../app/assets/permissions.py#L73)). Admin, manager o supervisor, también en read-only. El alcance es el de los listados y el costo nunca aparece para read-only, porque `can_view_cost` lo excluye.
- **CV**: `can_view_consumables` ([app/assets/permissions.py:98](../../app/assets/permissions.py#L98)). Admin, manager o supervisor; aquí read-only no excluye.
- **CO**: `can_operate_consumables` ([app/assets/permissions.py:102](../../app/assets/permissions.py#L102)). Admin o manager, sin read-only.
- **Cat**: `can_manage_catalog` ([app/assets/permissions.py:47](../../app/assets/permissions.py#L47)). Igual que Admin.

Todas las vistas, salvo `api_capture`, llevan `@login_required(login_url='/home/')`.

### Dashboard, categorías y bodegas

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/` | [dashboard](../../app/assets/views.py#L56) | `dashboard.html` | GET | Ver |
| `/assets/categories/` | [category_list](../../app/assets/views.py#L73) | `category_list.html` | GET | Admin |
| `/assets/categories/new/` | [category_create](../../app/assets/views.py#L81) | `category_form.html` | GET, POST | Admin |
| `/assets/categories/<id>/edit/` | [category_update](../../app/assets/views.py#L97) | `category_form.html` | GET, POST | Admin |
| `/assets/categories/<id>/toggle/` | [category_toggle](../../app/assets/views.py#L115) | (redirect) | POST | Admin |
| `/assets/warehouses/` | [warehouse_list](../../app/assets/views.py#L127) | `warehouse_list.html` | GET | Admin |
| `/assets/warehouses/new/` | [warehouse_create](../../app/assets/views.py#L135) | `warehouse_form.html` | GET, POST | Admin |
| `/assets/warehouses/<id>/edit/` | [warehouse_update](../../app/assets/views.py#L151) | `warehouse_form.html` | GET, POST | Admin |
| `/assets/warehouses/<id>/toggle/` | [warehouse_toggle](../../app/assets/views.py#L169) | (redirect) | POST | Admin |

Cada cuadro de resumen del dashboard enlaza a la lista que da su número ([dashboard_counts](../../app/assets/selectors.py#L305)): Assets, Available y Assigned abren el listado de activos sin filtro o con `?status=available`/`assigned`; Discontinued / retired usa `?status=discontinued_retired`, la opción combinada del filtro de estado ([asset_list_for_user](../../app/assets/selectors.py#L95)); Active assignments abre `/assets/assignments/` y Pending returns `?scope=pending`.

Otros elementos del dashboard:

- **Alcance**: la línea de descripción dice qué datos se ven según el rol: todas las localizaciones (admin), la localización del manager o supervisor más el stock disponible en bodegas centrales, o solo las asignaciones activas del usuario ([dashboard_scope_label](../../app/assets/selectors.py#L269)).
- **Borradores por revisar**: si quien puede gestionar activos tiene borradores del agente de captura pendientes, aparece un aviso con enlace a `?review=pending` ([views.py:68](../../app/assets/views.py#L70)).
- **Pending returns**: muestra la fecha de baja del empleado y los días transcurridos, ordenado de la baja más antigua a la más reciente; las fechas no válidas van al final ([dashboard_pending_returns](../../app/assets/selectors.py#L256)).

### Activos

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/assets/` | [asset_list](../../app/assets/views.py#L181) | `asset_list.html` | GET | Ver, con alcance por selector |
| `/assets/assets/new/` | [asset_create](../../app/assets/views.py#L221) | `asset_form.html` | GET, POST | Admin; los campos de costo solo aparecen con `can_view_cost` |
| `/assets/assets/<id>/` | [asset_detail](../../app/assets/views.py#L277) | `asset_detail.html` | GET; POST guarda la ficha técnica | GET: Ver si `can_view_asset`. POST: Admin, solo en computador o tablet ([app/assets/views.py:293](../../app/assets/views.py#L293)) |
| `/assets/assets/<id>/edit/` | [asset_update](../../app/assets/views.py#L244) | `asset_form.html` | GET, POST | Admin |
| `/assets/assets/<id>/photo/` | [asset_photo_add](../../app/assets/views.py#L370) | `asset_photo_form.html` | GET, POST | Admin |
| `/assets/assets/<id>/technical/pdf/` | [asset_technical_pdf](../../app/assets/views.py#L354) | (PDF) | GET | Ver si `can_view_asset`; solo computador o tablet |
| `/assets/assets/<id>/move/` | [asset_move](../../app/assets/views.py#L394) | `asset_move_form.html` | GET, POST | Admin |
| `/assets/assets/<id>/discontinue/` | [asset_discontinue](../../app/assets/views.py#L419) | `asset_move_form.html` | GET, POST | Admin |

Pestaña **Software** del detalle (P-18):
- Aparece en computadores y tablets, entre Technical y History, solo si `can_view_software` lo permite ([views.py:357](../../app/assets/views.py#L357)).
- Muestra el total de programas, la fecha y el origen de la última captura, un buscador `software_q` (nombre, versión o fabricante, sin distinguir mayúsculas) y una tabla Name, Version, Publisher e Installed de 10 filas por página (`software_page`). Lee con [software_for_asset](../../app/assets/selectors.py#L354), que devuelve un queryset vacío sin permiso.
- Se abre con `software_page`, `software_q` o `tab=software`, y cede ante Technical y History.
- History y el PDF técnico muestran `changed_fields` a través de [visible_changed_fields](../../app/assets/selectors.py#L368), que quita la clave `software` a quien no puede ver el software ([reports.py:649](../../app/assets/reports.py#L649)). Lo guardado no cambia.

### Asignaciones y My Assets

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/assets/<id>/assign/` | [assign_asset](../../app/assets/views.py#L444) | `assignment_form.html` | GET, POST | Asig, y además `can_view_asset` |
| `/assets/assignments/` (`?scope=active\|history\|pending`) | [assignment_list](../../app/assets/views.py#L478) | `assignment_list.html` | GET | Ver, con alcance por selector |
| `/assets/assignments/<id>/return/` | [assignment_return](../../app/assets/views.py#L511) | `return_form.html` | GET, POST | Asig, y además `can_access_location` |
| `/assets/assignments/<id>/reassign/` | [assignment_reassign](../../app/assets/views.py#L545) | `assignment_form.html` | GET, POST | Asig, y además `can_access_location` |
| `/assets/my-assets/` | [my_assets](../../app/assets/views.py#L578) | `my_assets.html` | GET | Cualquier usuario autenticado; sin `Employee` la lista sale vacía. Muestra la columna "Technical sheet" con el autoescaneo si `ASSETS_SELF_SCAN_ENABLED` está activo |
| `/assets/my-assets/<assignment_id>/scan/` | [my_asset_scan](../../app/assets/views.py#L628) | (descarga `scan-<asset_id>.cmd`) | POST, con CSRF | Empleado dueño de la asignación activa de un computador o tablet (`can_self_scan`) |
| `/assets/my-assets/scan-status/<ticket_id>/` | [my_asset_scan_status](../../app/assets/views.py#L657) | (JSON) | GET | Solo el dueño del ticket; 404 para cualquier otro |
| `/assets/my-assets/scan-status/<ticket_id>/cancel/` | [my_asset_scan_cancel](../../app/assets/views.py#L667) | (JSON o redirect) | POST, con CSRF | Solo el dueño del ticket, y solo si sigue pendiente |

### Uniformes y vehículos

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/uniforms/` | [uniform_list](../../app/assets/views.py#L967) | `uniform_list.html` | GET | Ver |
| `/assets/uniforms/new/` | [uniform_create](../../app/assets/views.py#L996) | `asset_form.html` | GET, POST | Admin |
| `/assets/uniforms/assignments/<id>/replace/` | [uniform_replace](../../app/assets/views.py#L1023) | `uniform_replace_form.html` | GET, POST | Asig, y además `can_access_location` |
| `/assets/vehicles/` (`?due=<días>`) | [vehicle_list](../../app/assets/views.py#L1068) | `vehicle_list.html` | GET | Ver |
| `/assets/vehicles/new/` | [vehicle_create](../../app/assets/views.py#L1104) | `asset_form.html` | GET, POST | Admin |
| `/assets/vehicles/<id>/sheet/` | [vehicle_update](../../app/assets/views.py#L1148) | `asset_form.html` | GET, POST | Admin |
| `/assets/vehicles/<id>/assign/` | [vehicle_assign](../../app/assets/views.py#L1178) | `assignment_form.html` | GET, POST | Asig, y además `can_view_asset` |
| `/assets/vehicles/assignments/<id>/return/` | [vehicle_return](../../app/assets/views.py#L1219) | `return_form.html` | GET, POST | Asig, y además `can_access_location` |

### Proveedores y consumibles

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/providers/` | [provider_list](../../app/assets/views.py#L1293) | `provider_list.html` | GET | Cat |
| `/assets/providers/new/` | [provider_create](../../app/assets/views.py#L1303) | `provider_form.html` | GET, POST | Cat |
| `/assets/providers/<id>/edit/` | [provider_update](../../app/assets/views.py#L1319) | `provider_form.html` | GET, POST | Cat |
| `/assets/providers/<id>/toggle/` | [provider_toggle](../../app/assets/views.py#L1337) | (redirect) | POST | Cat |
| `/assets/consumables/materials/` | [consumable_material_list](../../app/assets/views.py#L1349) | `consumable_material_list.html` | GET | Cat |
| `/assets/consumables/materials/new/` | [consumable_material_create](../../app/assets/views.py#L1362) | `consumable_material_form.html` | GET, POST | Cat |
| `/assets/consumables/materials/<id>/edit/` | [consumable_material_update](../../app/assets/views.py#L1382) | `consumable_material_form.html` | GET, POST | Cat |
| `/assets/consumables/materials/<id>/toggle/` | [consumable_material_toggle](../../app/assets/views.py#L1405) | (redirect) | POST | Cat |
| `/assets/consumables/` | [consumable_lot_list](../../app/assets/views.py#L1428) | `consumable_lot_list.html` | GET | CV |
| `/assets/consumables/lots/<id>/` | [consumable_lot_detail](../../app/assets/views.py#L1457) | `consumable_lot_detail.html` | GET | CV, con alcance por selector |
| `/assets/consumables/receive/` | [consumable_receive](../../app/assets/views.py#L1483) | `consumable_operation_form.html` | GET, POST | CO |
| `/assets/consumables/lots/<id>/consume/` | [consumable_consume](../../app/assets/views.py#L1511) | `consumable_operation_form.html` | GET, POST | CO, con alcance por selector |
| `/assets/consumables/lots/<id>/return/` | [consumable_return](../../app/assets/views.py#L1545) | `consumable_operation_form.html` | GET, POST | CO, con alcance por selector |
| `/assets/consumables/lots/<id>/adjust/` | [consumable_adjust](../../app/assets/views.py#L1579) | `consumable_operation_form.html` | GET, POST | CO, con alcance por selector |
| `/assets/consumables/reconciliation/` | [consumable_reconciliation](../../app/assets/views.py#L1659) | `consumable_reconciliation.html` | GET | CV |
| `/assets/consumables/report/` | [consumable_report](../../app/assets/views.py#L1634) | `consumable_report.html` | GET | CV |
| `/assets/consumables/lots/export/` (`/excel/`, `/pdf/`) | [consumable_lot_export](../../app/assets/views.py#L1699), [excel](../../app/assets/views.py#L1711), [pdf](../../app/assets/views.py#L1723) | (CSV, XLS o PDF) | GET | CV |
| `/assets/consumables/report/export/` (`/excel/`, `/pdf/`) | [consumable_report_export](../../app/assets/views.py#L1735), [excel](../../app/assets/views.py#L1746), [pdf](../../app/assets/views.py#L1757) | (CSV, XLS o PDF) | GET | CV |

### Reportes, captura y costo

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/reports/` | [report_list](../../app/assets/views.py#L733) | `report_list.html` | GET | Rep |
| `/assets/reports/export/` (`/excel/`, `/pdf/`) | [report_export](../../app/assets/views.py#L753), [excel](../../app/assets/views.py#L764), [pdf](../../app/assets/views.py#L777) | (CSV, XLS o PDF) | GET | Rep |
| `/assets/api/capture/` | [api_capture](../../app/assets/views.py#L799) | (JSON) | POST, sin CSRF | Token Bearer de `CaptureDevice`, sin sesión |
| `/assets/api/self-scan/` | [api_self_scan](../../app/assets/views.py#L684) | (JSON) | POST, sin CSRF | Ticket Bearer de `CaptureTicket` (autoescaneo), sin sesión |
| `/assets/capture-devices/` | [capture_device_list](../../app/assets/views.py#L876) | `capture_device_list.html` | GET; POST emite un token | Admin |
| `/assets/capture-devices/script/` | [capture_script_download](../../app/assets/views.py#L942) | (descarga `capture-agent.cmd`) | GET | Admin |
| `/assets/capture-devices/<id>/revoke/` | [capture_device_revoke](../../app/assets/views.py#L955) | (redirect) | POST | Admin |
| `/assets/capture-devices/<id>/renew/` | [capture_device_renew](../../app/assets/views.py#L920) | `capture_device_list.html` (muestra el token nuevo una vez) | POST | Admin |
| `/assets/cost-managers/` | [cost_manager_list](../../app/assets/views.py#L708) | `cost_manager_list.html` | GET | Admin; el botón solo aparece con [can_grant_cost](../../app/assets/permissions.py#L47) y nunca en la fila propia |
| `/assets/cost-managers/<id>/toggle/` | [cost_manager_toggle](../../app/assets/views.py#L718) | (redirect) | POST | Superadmin o admin con permiso de costo; nunca sobre sí mismo ([set_cost_manager](../../app/assets/services.py#L1051)). El intento rechazado se audita como `denied`. |

En total hay 65 rutas ([app/assets/urls.py:8](../../app/assets/urls.py#L8) a [app/assets/urls.py:74](../../app/assets/urls.py#L74)).

## Modelos

Todos están en `app/assets/models.py`.

| Modelo | Definición | Campos clave | Notas |
|---|---|---|---|
| `AssetCategory` | [models.py:128](../../app/assets/models.py#L128) | `code` único, `kind` (computer, tablet, peripheral, furniture, uniform, vehicle, other), `requires_serial`, `requires_inventory_number`, `requires_technical_sheet` | `kind` decide qué ficha se usa. `requires_technical_sheet` no se valida en ningún servicio. |
| `Warehouse` | [models.py:147](../../app/assets/models.py#L147) | `code` único, `warehouse_type` (central, secondary, discontinued), `parent` (FK a sí misma), `is_central` | `uniq_active_central_warehouse`: una sola bodega central activa ([models.py:166](../../app/assets/models.py#L166)). No se relaciona con `Locations`. |
| `Asset` | [models.py:177](../../app/assets/models.py#L177) | `category` y `current_warehouse` (PROTECT), `serial_number`, `inventory_number`, `status` (available, assigned, discontinued, retired, maintenance), `needs_review` (borrador del agente pendiente de número de inventario; filtro `?review=pending` del listado y aviso de Capture devices, que solo cuentan borradores activos que no estén retirados ni descontinuados: [_pending_review](../../app/assets/selectors.py#L122)), campos de costo `acquisition_cost`, `purchase_date`, `supplier`, `replacement_cost`, `cost_updated_*` | Serial e inventario son únicos cuando no están vacíos ([models.py:242](../../app/assets/models.py#L242), [models.py:247](../../app/assets/models.py#L247)). Los costos deben ser ≥ 0 ([models.py:252](../../app/assets/models.py#L252)). |
| `AssetPhoto` | [models.py:266](../../app/assets/models.py#L266) | `image` en `assets/photos/`, `is_primary` | Una sola foto principal por activo ([models.py:282](../../app/assets/models.py#L282)). |
| `ComputerAssetDetail` | [models.py:293](../../app/assets/models.py#L293) | Relación 1:1 con `Asset` (CASCADE), OS, CPU, RAM, `disks` y `mac_addresses` (JSON), `capture_source`, `captured_at`, `received_at`, `raw_payload` | Se crea vacía al dar de alta un computador o tablet ([services.py:490](../../app/assets/services.py#L490)). Desde P-18, `raw_payload` no guarda la lista de software. |
| `ComputerSoftware` | [models.py:333](../../app/assets/models.py#L333) | `asset` (CASCADE, `related_name='software_items'`), `name`, `version`, `publisher`, `install_date`, `capture_source`, `captured_at` | Software instalado (P-18), migración `0008`. Índices en (asset, name) y name. Cada captura reemplaza la lista completa del equipo. |
| `VehicleDetail` | [models.py:357](../../app/assets/models.py#L357) | `license_plate` y `vin` únicos ([models.py:363](../../app/assets/models.py#L363)), `mileage`, `soat_*`, `technomechanical_*`, `insurance_*` | Sin adjuntos de documentos. |
| `UniformDetail` | [models.py:395](../../app/assets/models.py#L395) | `uniform_code` único ([models.py:401](../../app/assets/models.py#L401)), `garment_type`, `size`, `lot_code`, `replaces_uniform` (FK a sí misma) | Cada prenda es un `Asset`. |
| `AssetVersion` | [models.py:421](../../app/assets/models.py#L421) | `version_number`, `snapshot`, `changed_fields`, `source` (manual, agent, upgrade, import) | `version_number` es único por activo ([models.py:442](../../app/assets/models.py#L442)). El snapshot no incluye costos ([services.py:170](../../app/assets/services.py#L170)). |
| `AssetAssignment` | [models.py:455](../../app/assets/models.py#L455) | `asset`, `employee` y `location` (PROTECT), `assigned_at`, `returned_at`, `return_reason`, `final_status` | Una sola asignación activa por activo, es decir con `returned_at` nulo ([models.py:494](../../app/assets/models.py#L494)). |
| `WarehouseMovement` | [models.py:510](../../app/assets/models.py#L510) | `from_warehouse`, `to_warehouse`, `movement_type` (entry, exit, transfer, discontinuation, retirement, return), `reason` | Kardex del activo. |
| `Provider` | [models.py:552](../../app/assets/models.py#L552) | `code` único, `vendor` y `subcontractor` opcionales (SET_NULL) | Proveedor de consumibles. |
| `ConsumableMaterial` | [models.py:581](../../app/assets/models.py#L581) | `code` único, `unit_of_measure`, `ownership` (company, third_party), `minimum_stock` | `minimum_stock` ≥ 0 ([models.py:598](../../app/assets/models.py#L598)). |
| `ConsumableLot` | [models.py:608](../../app/assets/models.py#L608) | `material`, `lot_code`, `warehouse`, `provider`, `project` (FK `workOrder`, SET_NULL), `quantity_received`, `quantity_on_hand`, `unit_cost` | Único por (material, lote, bodega, proveedor) ([models.py:647](../../app/assets/models.py#L647)). Las cantidades deben ser ≥ 0 ([models.py:651](../../app/assets/models.py#L651)). |
| `ConsumableMovement` | [models.py:665](../../app/assets/models.py#L665) | `movement_type` (receipt, consumption, return, adjustment), `direction` (increase, decrease, nullable), `quantity`, `employee`, `project`, `provider` | `quantity` > 0 ([models.py:721](../../app/assets/models.py#L721)). |
| `CaptureDevice` | [models.py:735](../../app/assets/models.py#L735) | `user` (PROTECT), `device_identifier` único, `token_hash` único (SHA-256), `is_active`, `last_seen_at`, `revoked_at`, `expires_at` (nulo = sin vencimiento; [is_expired](../../app/assets/models.py#L760)) | El token en claro no se guarda. |
| `CaptureTicket` | [models.py:764](../../app/assets/models.py#L764) | `user`, `asset` y `assignment` (PROTECT), `token_hash` único, `expires_at`, `used_at`, `result` (pending, captured, rejected, expired, cancelled; `superseded` solo histórico), `result_code`, `result_detail`, `created_ip` | Ticket de un solo uso del autoescaneo (P-15). Índice (user, created_at). |
| `AssetAuditLog` | [models.py:801](../../app/assets/models.py#L801) | `entity_type`, `entity_id` (texto), `action`, `before` y `after` (JSON), `reason`, `user`, `capture_device`, `capture_ticket`, `ip_address`, `user_agent` | Índices en (entity_type, entity_id), created_at y user ([models.py:834](../../app/assets/models.py#L834)). Las categorías se auditan con `entity_type='asset'` ([services.py:326](../../app/assets/services.py#L326)). |

Modelos externos que se usan: `Employee`, `Locations`, `employeeLocation`, `vendor`, `subcontractor` y `workOrder` ([models.py:5](../../app/assets/models.py#L5)). El flag `Employee.is_asset_cost_manager` está en [app/workOrder/models.py:74](../../app/workOrder/models.py#L74).

## Roles con acceso

Base de cálculo:
- `get_employee` devuelve el `Employee` activo enlazado al usuario ([permissions.py:7](../../app/assets/permissions.py#L7)).
- `is_admin` es súper admin, admin o **`User.is_staff`**, aunque el usuario no tenga `Employee` ([permissions.py:17](../../app/assets/permissions.py#L17)).

| Acción (servidor) | Súper admin / Admin | Admin read-only | Manager | Supervisor | Empleado sin flags | Staff sin Employee |
|---|---|---|---|---|---|---|
| Ver dashboard, activos, uniformes, vehículos y asignaciones | Todo | Todo | Asignados en su `Location` y disponibles en la bodega central | Igual que manager | Solo sus asignaciones activas ([selectors.py:81](../../app/assets/selectors.py#L81)) | Todo |
| Catálogos, alta, edición, movimientos, descontinuación, fotos y ficha técnica | Sí | No | No | No | No | Sí |
| Asignar, devolver, reasignar y reponer uniforme | Sí | No | Solo en su `Location` exacta y desde la bodega central ([services.py:774](../../app/assets/services.py#L774), [services.py:788](../../app/assets/services.py#L788)) | No | No | Sí |
| Devolver como descontinuado o retirado | Sí | No | No ([services.py:870](../../app/assets/services.py#L870)) | No | No | Sí |
| Ver y editar costo (`can_view_cost`) | Solo con `is_asset_cost_manager` ([permissions.py:37](../../app/assets/permissions.py#L37)) | No | No | No | No | No, porque exige `Employee` |
| Otorgar el flag de costo | Sí, cualquier admin, también a sí mismo ([services.py:1051](../../app/assets/services.py#L1051)) | No | No | No | No | Sí |
| Ver consumibles | Todo | Todo | Lotes cuyo proyecto está en su `Location` ([selectors.py:396](../../app/assets/selectors.py#L396)) | Igual que manager | No | Todo |
| Operar consumibles (recepción, consumo, devolución, ajuste) | Sí | No | Solo en proyectos de su `Location` ([services.py:2547](../../app/assets/services.py#L2547)) | No | No | Sí |
| Proveedores y materiales | Sí | No | No | No | No | Sí |
| Reportes y exportaciones de activos | Todo, con costo si tiene el flag | No ([permissions.py:64](../../app/assets/permissions.py#L64)) | Su alcance, sin costo | Su alcance, sin costo | No | Todo, sin costo |
| Dispositivos de captura y cost managers | Sí | No | No | No | No | Sí |
| My Assets | Propias | Propias | Propias | Propias | Propias | Lista vacía |
| Ver el software instalado de un computador o tablet (P-18) | Todo ([permissions.py:77](../../app/assets/permissions.py#L77)) | Todo | Solo los que tiene asignados hoy | Solo los que tiene asignados hoy | Solo los que tiene asignados hoy | Todo |
| Autoescanear su computador o tablet asignado (P-15) | Solo los propios | Solo los propios | Solo los propios | Solo los propios | Solo los propios | No, porque exige `Employee` ([permissions.py:106](../../app/assets/permissions.py#L106)) |

Control en servidor y control visual:
- **Servidor**: cada vista llama a un `_require_*` o a `can_*` ([views.py:45](../../app/assets/views.py#L45), [views.py:1260](../../app/assets/views.py#L1260)), y los servicios vuelven a comprobar con `_assert_*`. Un manager queda restringido aunque también sea admin, porque los servicios evalúan `is_manager` sin excluir a los admins ([services.py:774](../../app/assets/services.py#L774)).
- **Visual**: el sidebar muestra u oculta los enlaces de inventario con `asset_nav`, que calcula el context processor [asset_nav](../../app/assets/context_processors.py#L52) con los mismos predicados que protegen cada vista (`can_manage_assets`, `can_manage_catalog`, `can_view_consumables`, `can_view_reports`). Un admin read-only solo ve lo que puede abrir ([sidebar.html:70](../../app/templates/partials/sidebar.html#L70)). Los botones de los templates dependen de `can_manage`, `can_assign` y `can_view_cost`, que calcula la vista.
- **Costo**: los formularios quitan los campos de costo. Los selectores los difieren con `defer()` y los templates y reportes los muestran solo con `can_view_cost` ([reports.py:125](../../app/assets/reports.py#L125), [asset_detail.html:120](../../app/templates/assets/asset_detail.html#L120)).

## Reglas de negocio

### Categorías y bodegas
- El código de categoría y el de bodega son únicos; un `IntegrityError` se traduce en un mensaje ([services.py:334](../../app/assets/services.py#L334)).
- Una bodega no puede ser su propio padre ([services.py:403](../../app/assets/services.py#L403)).
- No se puede desactivar una bodega que todavía tiene activos activos ([services.py:405](../../app/assets/services.py#L405)).
- Hay una sola bodega central activa (constraint en [models.py:166](../../app/assets/models.py#L166)).

### Activos
- Todo activo nuevo nace `available` en la bodega central ([services.py:447](../../app/assets/services.py#L447)). El formulario repite esta validación ([forms.py:144](../../app/assets/forms.py#L144)).
- La categoría y la bodega deben estar activas. El serial y el número de inventario son obligatorios cuando la categoría lo exige ([services.py:268](../../app/assets/services.py#L268)).
- Al crear un activo se registran un movimiento `entry`, la versión 1 y una auditoría `create` ([services.py:487](../../app/assets/services.py#L487)).
- Si un usuario sin `can_view_cost` envía costos, se audita la denegación y se lanza un error ([services.py:455](../../app/assets/services.py#L455), [services.py:525](../../app/assets/services.py#L525)).
- Todo cambio de costo genera una auditoría adicional `cost/cost_change` ([services.py:611](../../app/assets/services.py#L611)).
- Cambiar la bodega desde el formulario de edición requiere que el activo no tenga una asignación activa. Genera un movimiento `transfer` ([services.py:546](../../app/assets/services.py#L546)).
- La foto principal se reemplaza: al marcar una nueva, la anterior se desmarca ([services.py:643](../../app/assets/services.py#L643)).
- Para mover un activo hace falta un motivo, un destino distinto al actual y que no tenga asignación activa ([services.py:666](../../app/assets/services.py#L666)).
  - `discontinuation` y `retirement` solo pueden ir a una bodega de tipo `discontinued`, y ningún otro tipo de movimiento puede ir a una de ellas ([services.py:219](../../app/assets/services.py#L219)).
  - `return` deja el activo en `available` ([services.py:695](../../app/assets/services.py#L695)).
- Un activo que ya está descontinuado o retirado no puede volver a descontinuarse ni retirarse ([services.py:676](../../app/assets/services.py#L676)).
- La ficha técnica manual solo aplica a computador o tablet. Crea una versión y una auditoría únicamente si algo cambió ([services.py:1925](../../app/assets/services.py#L1925)).

### Asignaciones
- Solo se asignan activos activos y `available` que no tengan otra asignación activa. La comprobación se hace con `select_for_update` ([services.py:800](../../app/assets/services.py#L800)).
- La localización debe estar activa. Por defecto es `Employee.Location`, y también se acepta una de `employeeLocation` ([services.py:250](../../app/assets/services.py#L250)).
- El empleado debe estar activo ([services.py:772](../../app/assets/services.py#L772)).
- Al asignar, el activo pasa a `assigned` y se registra un movimiento `exit` desde su bodega ([services.py:819](../../app/assets/services.py#L819)).
- Para devolver hace falta un motivo. `returned_at` no puede ser anterior a `assigned_at` ([services.py:245](../../app/assets/services.py#L245)).
  - El estado final puede ser available, maintenance, discontinued o retired.
  - Descontinuar o retirar en la devolución exige ser admin y una bodega de tipo `discontinued` ([services.py:233](../../app/assets/services.py#L233)).
- La reasignación cierra la asignación activa con `final_status='assigned'` y crea la nueva en la misma transacción ([services.py:1014](../../app/assets/services.py#L1014)). No genera `WarehouseMovement`.
- "Pending returns" lista asignaciones activas de empleados inactivos. `termination_date` es texto y se interpreta con varios formatos; si no se puede leer se muestra "No valid date" ([selectors.py:31](../../app/assets/selectors.py#L31), [views.py:495](../../app/assets/views.py#L495)).

### Uniformes
- Una prenda es un `Asset` de categoría `uniform` con `UniformDetail`. Exige código, tipo, talla y lote ([services.py:2019](../../app/assets/services.py#L2019)).
- La reposición devuelve la prenda anterior como `available` en su bodega y asigna la nueva al mismo empleado y localización. Enlaza `replaces_uniform` y audita la acción `replacement` ([services.py:2113](../../app/assets/services.py#L2113), [services.py:2162](../../app/assets/services.py#L2162)).

### Vehículos
- Placa y VIN son obligatorios, se guardan en mayúsculas y son únicos ([services.py:2208](../../app/assets/services.py#L2208)).
- El kilometraje nunca puede bajar: ni al editar, ni al asignar (kilometraje inicial), ni al devolver (kilometraje final) ([services.py:2303](../../app/assets/services.py#L2303), [services.py:2371](../../app/assets/services.py#L2371), [services.py:2427](../../app/assets/services.py#L2427)).
- Alertas de documentos (SOAT, revisión tecnomecánica, seguro):
  - Estado `expired` si ya venció, `due` si vence en 30 días o menos, `ok` en otro caso ([selectors.py:357](../../app/assets/selectors.py#L357)).
  - El listado se puede filtrar con `?due=N` ([selectors.py:343](../../app/assets/selectors.py#L343)).

### Consumibles
- La recepción suma al lote existente (material, lote, bodega, proveedor) o crea uno nuevo ([services.py:2737](../../app/assets/services.py#L2737)).
  - Un lote que ya tiene proyecto no acepta un proyecto distinto ([services.py:2787](../../app/assets/services.py#L2787)).
  - Si se informa `unit_cost`, sobrescribe el costo del lote ([services.py:2797](../../app/assets/services.py#L2797)).
  - Para un manager el proyecto es obligatorio ([services.py:2751](../../app/assets/services.py#L2751)).
- El consumo exige proyecto, que debe ser el mismo del lote si este tiene uno, y un empleado responsable activo. No puede superar el saldo ([services.py:2860](../../app/assets/services.py#L2860), [services.py:2873](../../app/assets/services.py#L2873)).
- La devolución suma al saldo del lote ([services.py:2952](../../app/assets/services.py#L2952)). No puede superar lo consumido de ese lote en ese proyecto menos lo ya devuelto; si ni la devolución ni el lote tienen proyecto, el tope es el del lote completo ([_returnable_quantity](../../app/assets/services.py#L2940)).
- El ajuste exige dirección y motivo. Un ajuste `decrease` no puede superar el saldo ([services.py:2985](../../app/assets/services.py#L2985)).
- Todas las operaciones de saldo bloquean el lote con `select_for_update(of=('self',))` y auditan el lote con su estado antes y después.
- La conciliación calcula: esperado = recepciones + devoluciones + ajustes de aumento − consumos − ajustes de disminución, y lo compara con `quantity_on_hand` ([views.py:1666](../../app/assets/views.py#L1666), [selectors.py:452](../../app/assets/selectors.py#L452)).
- El stock bajo se define como `quantity_on_hand` ≤ `material.minimum_stock` ([selectors.py:437](../../app/assets/selectors.py#L437)).

### Costo y auditoría
- `set_cost_manager` solo acepta como destino a un admin o súper admin activo y no read-only ([services.py:1053](../../app/assets/services.py#L1053)).
- La auditoría guarda la IP: toma `X-Forwarded-For` si viene, y si no `REMOTE_ADDR`. También guarda el user agent ([services.py:64](../../app/assets/services.py#L64)).

## Endpoint de captura

`POST /assets/api/capture/`, sin CSRF y solo por POST ([views.py:797](../../app/assets/views.py#L797)).

- **Autenticación**: cabecera `Authorization: Bearer <token>` ([views.py:789](../../app/assets/views.py#L789)).
  - El token se busca por su SHA-256 ([services.py:1106](../../app/assets/services.py#L1106)) entre dispositivos activos, no revocados, no vencidos ([services.py:1365](../../app/assets/services.py#L1365)) y con usuario activo. Cada uso actualiza `last_seen_at` ([services.py:1357](../../app/assets/services.py#L1357)).
  - Los tokens se emiten desde `/assets/capture-devices/` con `secrets.token_urlsafe(32)` y se muestran una sola vez ([services.py:1240](../../app/assets/services.py#L1240)).
- **Revocación**: el botón **Revoke** de la lista pide confirmación en el navegador antes de enviar el POST ([capture_device_list.html:104](../../app/templates/assets/capture_device_list.html#L104)).
- **Renovación**: un dispositivo vencido o revocado se renueva desde la lista con **Renew token** ([renew_capture_device](../../app/assets/services.py#L1288)): genera un token nuevo con el vencimiento elegido, reactiva el dispositivo, invalida el token anterior y audita `update` con el motivo `Capture device token renewed`. Así se conserva el `device_identifier`, que es único. El seed de UAT usa el mismo servicio para rotar su token.
- **Script de TI**: `/assets/capture-devices/script/` descarga `capture-agent.cmd`, generado por [build_capture_script](../../app/assets/capture_script.py#L73) con la URL del endpoint. No lleva el token: lo pide al ejecutarse (`Read-Host -AsSecureString`), junto con el `asset_id` opcional. Comparte la lectura del equipo (`READ_COMPUTER_LINES`) con el script de autoescaneo ([self_scan_script.py](../../app/assets/self_scan_script.py#L18)), incluida la del software (P-18) y la marca y el modelo del equipo. Versiones: `it-capture-1.2` y `self-scan-1.2` (el alta por escaneo usa `register-scan-1.1`). La marca y el modelo solo llenan `Asset.brand` y `Asset.model` si están vacíos; los valores genéricos se descartan. La ficha técnica y su PDF (`write_asset_technical_pdf` en `reports.py`) muestran además el tipo de equipo y la tabla de periféricos que envía el alta por escaneo.
- **Lectura del software en Windows**: `Read-Software` recorre las claves `Uninstall` de HKLM (64 y 32 bits) y HKCU. Descarta componentes del sistema (`SystemComponent`), entradas hijas (`ParentKeyName`), parches (`ReleaseType` Update, Hotfix o Security Update) y duplicados de nombre y versión. No usa `Win32_Product`. Si falla, devuelve `null` y el servidor conserva la lista anterior.
- **Cuerpo**: `Content-Type: application/json` y un objeto JSON.
  - Campos permitidos: `asset_id`, `serial_number`, `hostname`, `os_name`, `os_version`, `architecture`, `processor`, `cores`, `threads`, `ram_total_mb`, `disks[]`, `gpu`, `mac_addresses[]`, `agent_version`, `captured_at` (ISO-8601) y `software[]` ([services.py:1095](../../app/assets/services.py#L1095)).
  - Se rechazan los campos prohibidos (inventario y costos) y cualquier campo desconocido ([services.py:1160](../../app/assets/services.py#L1160)). Ese rechazo se audita como `denied` ([services.py:1392](../../app/assets/services.py#L1392)).
  - Cada campo de texto tiene un largo máximo. Los enteros deben ser ≥ 0 y las listas deben ser listas.
  - **Software (P-18)** ([_capture_software](../../app/assets/services.py#L1199)): lista de objetos `name`, `version`, `publisher` e `install_date` (`AAAAMMDD` o `AAAA-MM-DD`; otro formato queda vacío). Más de 1500 programas se rechaza con 400. Los textos se recortan al largo del campo en vez de rechazar la captura; las entradas sin nombre o que no son objeto se descartan, y los duplicados de nombre y versión se ignoran sin distinguir mayúsculas.
- **Cómo se elige el activo**:
  1. Si viene `asset_id`, se usa ese activo; si no existe, error. Si el activo ya tiene un serial real, el serial detectado debe coincidir; si no, se rechaza con 400 (`serial_mismatch`, "Check the asset ID.") y se audita como `denied` ([services.py:1423](../../app/assets/services.py#L1423)). Si el activo no tiene serial real, se le registra el detectado, salvo que ya pertenezca a otro activo (`serial_in_use`) ([services.py:1432](../../app/assets/services.py#L1432)).
  2. Si no, se busca por `serial_number` sin distinguir mayúsculas ni espacios al inicio o al final. Si el serial es vacío o genérico, la captura se rechaza con 400 ("Send the asset_id of the asset to update.") y se audita como `denied`, para que dos equipos con el mismo serial genérico no se pisen ([services.py:1406](../../app/assets/services.py#L1406)).
  3. Si no hay coincidencia, se crea un activo "borrador" en la primera categoría activa de tipo computador o tablet y en la bodega central. Queda `available`, sin número de inventario y con `needs_review=True` ("Pending review"), y se registra un movimiento `entry` ([services.py:1451](../../app/assets/services.py#L1451) a [services.py:1503](../../app/assets/services.py#L1503)).
  - El activo debe ser computador o tablet ([services.py:1464](../../app/assets/services.py#L1464)).
  - Se actualiza `ComputerAssetDetail` con `capture_source='agent'` y se guarda `raw_payload`. Solo se escriben los campos técnicos que llegan con valor; los vacíos conservan el valor anterior ([services.py:1512](../../app/assets/services.py#L1512)). Se crean una `AssetVersion` con `source='agent'` y una auditoría `agent_capture` ligada al dispositivo.
  - Si llega `software`, [_replace_computer_software](../../app/assets/services.py#L1230) borra la lista anterior y guarda la nueva con el origen y la fecha de la captura; una lista vacía la deja vacía. Si el campo no llega, o el script no pudo leer el registro (envía `null`), se conserva la anterior. `AssetVersion.changed_fields.software` y el `after` de la auditoría guardan solo un resumen: `count`, `added_count`, `removed_count` y hasta 50 nombres agregados y quitados. `software` cuenta en `updated_fields` solo si hubo agregados o quitados.
- **Respuestas**:

| Código | Caso | Cuerpo |
|---|---|---|
| 201 | Se creó un activo | `asset_id`, `created: true`, `inventory_number`, `status`, `updated_fields`, `missing_fields`, `errors: []`, con `Cache-Control: no-store` ([views.py:859](../../app/assets/views.py#L859)) |
| 200 | Se actualizó un activo | Igual, con `created: false` |
| 401 | Token ausente, inválido o revocado | `error`, `errors` ([views.py:810](../../app/assets/views.py#L810)) |
| 400 | Content-Type incorrecto, JSON inválido, body que no es objeto o validación del servicio | `error`, `errors` |

## Autoescaneo del equipo asignado (P-15)

Permite que el empleado actualice la ficha técnica de su propio computador o tablet desde My Assets, sin token de administrador. Se activa con `ASSETS_SELF_SCAN_ENABLED`, encendido por defecto ([app/app/settings.py:47](../../app/app/settings.py#L47)); con `0` todos los endpoints responden 404.

- **Quién puede**: `can_self_scan` exige un `Employee` activo, una asignación activa suya, un activo `assigned` y de tipo computer o tablet ([permissions.py:106](../../app/assets/permissions.py#L106)). Incluye admins read-only. Ni siquiera un admin puede escanear equipos que no tiene asignados.
- **Emisión** ([issue_scan_ticket](../../app/assets/services.py#L1640)):
  - Límite de 10 tickets por usuario por hora ([services.py:1579](../../app/assets/services.py#L1579)).
  - Un solo ticket pendiente por usuario y activo. Mientras haya uno vigente, otro pedido se rechaza con `scan_in_progress` (409). Los pendientes vencidos pasan a `expired`. La comprobación bloquea la fila de la asignación (`select_for_update`).
  - El token es `secrets.token_urlsafe(32)`; se guarda solo su SHA-256. Vence a los 30 minutos ([services.py:1578](../../app/assets/services.py#L1578)).
  - La vista responde con el archivo `scan-<asset_id>.cmd` y las cabeceras `X-Scan-Ticket-Id`, `X-Scan-Status-Url` y `X-Scan-Cancel-Url` ([views.py:628](../../app/assets/views.py#L628)).
- **Script** ([build_scan_script](../../app/assets/self_scan_script.py#L92)): archivo híbrido batch/PowerShell en ASCII con CRLF. Lee CIM/WMI (BIOS, sistema operativo, CPU, RAM, discos, GPU, MAC) y el software instalado (`Read-Software`, P-18), y envía `POST /assets/api/self-scan/` con `Authorization: Bearer <ticket>`. Muestra en la consola el serial, el nombre del equipo y el resultado. Requiere Windows 10/11 con PowerShell 5.1.
- **Captura** ([self_scan_capture](../../app/assets/services.py#L1861)):
  1. El ticket se marca usado antes de validar, así que todo intento lo consume ([_consume_scan_ticket](../../app/assets/services.py#L1750)). Ticket inválido, vencido, usado o cancelado responde 401 con `invalid_ticket`, `ticket_expired`, `ticket_used` o `ticket_cancelled`.
  2. Validaciones en orden ([_validate_self_scan](../../app/assets/services.py#L1796)): payload (mismas reglas que la captura del agente), `asset_id` igual al del ticket, asignación todavía activa, serial registrado, serial detectado no genérico ([GENERIC_SERIALS](../../app/assets/services.py#L1580)) y serial coincidente sin distinguir mayúsculas ni espacios.
  3. Cada rechazo deja el ticket en `rejected` con su código y una auditoría `denied` fuera de la transacción, ligada al ticket. Los rechazos de serial guardan en `after.serials` el serial detectado y el registrado ([_reject_scan_ticket](../../app/assets/services.py#L1776)).
  4. Si todo es válido, actualiza solo los campos técnicos que llegan con valor, con `capture_source='self_scan'`. Crea una `AssetVersion` `self_scan` y una auditoría `self_capture`. Nunca modifica `Asset` ni la asignación. El software se reemplaza con las mismas reglas que en la captura del agente, con origen `self_scan`; un escaneo rechazado no lo toca.
- **Cancelación** ([cancel_scan_ticket](../../app/assets/services.py#L1727)): solo el dueño y solo con el ticket pendiente sin usar (409 `not_pending` en otro caso). Deja el ticket en `cancelled` con auditoría `cancel_scan_ticket`.
- **Estado** ([scan_ticket_status](../../app/assets/selectors.py#L588)): devuelve `status`, `error_code`, `message`, `updated_fields`, `serials`, `hint`, `expires_at`, `seconds_left` y `finished`. Un pendiente vencido se informa como `expired` aunque no se haya marcado todavía.
- **My Assets** ([my_assets.html](../../app/templates/assets/my_assets.html)):
  - Con un ticket pendiente, el botón queda en "Waiting for scan…" deshabilitado con "Cancel scan", también al recargar ([my_assets.html:94](../../app/templates/assets/my_assets.html#L94)).
  - Consulta el estado cada 3 segundos. Al capturar, el modal "Scan completed" redirige a los 10 segundos al detalle del activo con `?tab=technical` ([views.py:343](../../app/assets/views.py#L343)); "Stay here" cancela la redirección. Al rechazar o vencer, un modal de error muestra el motivo sin redirigir; en `serial_mismatch` compara ambos seriales.
- **Detalle del activo**: la ayuda del agente ("Get System Data / Update Data") solo la ven quienes administran activos. El usuario con el equipo asignado ve en su lugar un enlace a My Assets para usar el autoescaneo ([views.py:315](../../app/assets/views.py#L315)).

| Código | Caso |
|---|---|
| 200 | Captura correcta: `asset_id`, `updated_fields`, `missing_fields`, `errors: []`, `error_code: null` |
| 400 | `invalid_payload` (JSON inválido o campos no permitidos) o `asset_mismatch` |
| 401 | `invalid_ticket`, `ticket_expired`, `ticket_used`, `ticket_cancelled` |
| 403 | `assignment_inactive`, `serial_missing`, `serial_generic`, `serial_mismatch` (mensaje con ambos seriales, P-16) |
| 404 | `disabled` |

## Conexión con otros módulos

- **workOrder (catálogos)**: usa `Employee` (roles, `Location`, `termination_date`, `is_asset_cost_manager`), `Locations`, `employeeLocation`, `vendor` y `subcontractor`. Ver [workorder-catalogos.md](workorder-catalogos.md).
- **workOrder (órdenes)**: `ConsumableLot.project` y `ConsumableMovement.project` apuntan a `workOrder`, y el alcance del manager sale de `workOrder.Location` ([views.py:1282](../../app/assets/views.py#L1282)). Ver [workorder-ordenes.md](workorder-ordenes.md).
- **authentication**: las vistas redirigen a `/home/` si no hay sesión, y el menú está en el sidebar compartido. Ver [authentication.md](authentication.md).
- **mobile**: no hay dependencias directas en el código del módulo. Ver [mobile.md](mobile.md).
- **utils**: no usa `utils` (ni tarifas ni email). Ver [utils.md](utils.md).
- **Auth de Django**: `User` aparece en las auditorías (`created_by`, `updated_by`, `assigned_by`, etc.) y en `CaptureDevice.user`. `User.is_staff` cuenta como admin.

## Diferencias con el diseño (docs/assets-inventory)

| Diseño | Código |
|---|---|
| Todo intento denegado se registra como `denied` ([03:45](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | Las vistas devuelven 403 antes de llamar al servicio ([views.py:45](../../app/assets/views.py#L45)), así que los intentos desde la UI de usuarios sin rol no se auditan. Los `_deny` que ocurren dentro de `transaction.atomic` se revierten (ver Riesgos). |
| El flag de costo lo asigna quien administra roles, desde el formulario de empleado ([02:465](../assets-inventory/F0/02-modelo-datos.md)) | Se gestiona solo en `/assets/cost-managers/`, y puede hacerlo cualquier admin del módulo. No aparece en ningún formulario de `workOrder`. |
| Read-only/RRHH: lectura y reportes "según permiso, sin costo" ([03:31](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | Un read-only con flag de admin, manager o supervisor ve los reportes y exportaciones de su alcance, sin costo. Un read-only sin otros flags se trata como empleado común y no tiene reportes. |
| Usuario final: "solo My Assets" (F5 manual, [manual:46](../assets-inventory/F5/manual-usuario-por-rol.md)) | Cualquier `Employee` puede abrir el dashboard y los listados de activos, uniformes, vehículos y asignaciones, filtrados a sus asignaciones activas. El sidebar le muestra Assets, Uniforms y Vehicles. |
| Manager y supervisor ven "su localización exacta" ([03:12](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | Además ven todos los activos `available` de la bodega central ([selectors.py:79](../../app/assets/selectors.py#L79)). |
| Transición `discontinued` → `retired` permitida; `retired` sin salida ([02:490](../assets-inventory/F0/02-modelo-datos.md)) | `move_asset` impide retirar un activo descontinuado ([services.py:676](../../app/assets/services.py#L676)), pero un activo `retired` puede moverse con `return` y volver a `available` ([services.py:695](../../app/assets/services.py#L695)). |
| El borrador del agente se revisa antes de guardarse ([03:99](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | El borrador se guarda de inmediato como `available` en la bodega central, pero queda marcado `needs_review` y no se puede asignar hasta tener número de inventario. |
| Migración `assets.0002_seed_categories_warehouses` ([02:475](../assets-inventory/F0/02-modelo-datos.md)) | `0002` añade `direction`; las semillas de categorías y bodegas están en `0003_seed_catalogs`. Los datos de prueba viven en el comando `seed_assets_uat`. |
| El supervisor "solicita" asignaciones | No existe un flujo de solicitud. |
| Filtro por Location en el listado de activos (wireframe 5.1) y menú con Available, Discontinued y Movements | El listado filtra por categoría, estado (incluida la opción combinada Discontinued / retired), bodega y texto. El filtro por localización solo está en Reports. No hay pantalla de movimientos de activos aparte de la ficha. |
| Documentos de vehículo (P-05) | Solo metadatos y vencimientos, sin adjuntos. |
| Devolución de consumible "al proveedor" ([03:210](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | `return` aumenta el saldo del lote, es decir, se trata como reingreso. |
| Token revocado responde 401/403 (manual F5) | Responde 401. |

## Riesgos

1. **Cualquier dispositivo de captura puede modificar cualquier computador o tablet.** `capture_asset` busca el activo por `asset_id` o serial sin comprobar que esté asignado al usuario del dispositivo ([services.py:1451](../../app/assets/services.py#L1451), [services.py:1461](../../app/assets/services.py#L1461)). Con un token válido se puede sobrescribir la ficha técnica de otro equipo cuando ese activo no tiene un serial real registrado (si lo tiene, el serial debe coincidir), o crear borradores ilimitados (quedan en "Pending review") ([services.py:1488](../../app/assets/services.py#L1488)). No hay límite de peticiones y los intentos con token inválido no se auditan ([views.py:802](../../app/assets/views.py#L802)).
2. **Se pierden auditorías `denied`.** `_deny` escribe la auditoría y lanza la excepción. Si esto ocurre dentro de `transaction.atomic`, el rollback borra el registro:
   - en la segunda comprobación de manager de `reassign_asset` ([services.py:1000](../../app/assets/services.py#L1000));
   - en las denegaciones de `return_assignment` y `assign_asset` cuando se llaman desde `replace_uniform` ([services.py:2143](../../app/assets/services.py#L2143)), `assign_vehicle` ([services.py:2372](../../app/assets/services.py#L2372)) y `return_vehicle` ([services.py:2428](../../app/assets/services.py#L2428)).
3. **El costo se difiere, no se elimina.** `defer()` carga el campo de forma diferida cuando alguien lo accede ([selectors.py:55](../../app/assets/selectors.py#L55)). Si un template nuevo o un export olvida comprobar `can_view_cost`, el costo se filtra.
4. **Un admin que también es manager queda limitado como manager** en asignar, devolver, reasignar y consumibles ([services.py:774](../../app/assets/services.py#L774), [services.py:2550](../../app/assets/services.py#L2550)).
5. **Posible caída en `vehicle_list`.** `AssetForm` permite crear un activo de categoría `vehicle` sin `VehicleDetail` ([forms.py:106](../../app/assets/forms.py#L106)). Después, `vehicle_list` accede a `vehicle.vehicle_detail` sin protección ([views.py:1085](../../app/assets/views.py#L1085)), lo que probablemente lanza `RelatedObjectDoesNotExist` (sin confirmar en ejecución).
6. **Lotes invisibles para el manager.** Un lote sin proyecto no lo ve ningún manager o supervisor ([selectors.py:396](../../app/assets/selectors.py#L396)).
7. **Auditoría de consumibles sin IP.** Las denegaciones de consumibles no pasan `request`, así que se guardan sin IP ni user agent ([services.py:2525](../../app/assets/services.py#L2525), [services.py:2564](../../app/assets/services.py#L2564)).
8. **La IP de auditoría se puede falsear.** Se confía en `X-Forwarded-For` sin validar que venga de un proxy de confianza ([services.py:67](../../app/assets/services.py#L67)).
9. **Acceso inconsistente del empleado común.** Puede abrir la ficha de un activo que tuvo en el pasado, porque `can_view_asset` usa también asignaciones cerradas ([selectors.py:147](../../app/assets/selectors.py#L147)). Al abrirla ve movimientos, auditoría con nombres de usuario y versiones ([views.py:328](../../app/assets/views.py#L328)).
10. **Toggles sin transacción.** Los toggles de proveedor y material guardan sin `transaction.atomic` ([services.py:2639](../../app/assets/services.py#L2639)). La emisión, renovación y revocación de tokens ya verifican `can_manage_assets` en el servicio y auditan el intento denegado ([services.py:1214](../../app/assets/services.py#L1214), [services.py:1324](../../app/assets/services.py#L1324)).
11. **Riesgos del seed UAT.** Basta `--confirm` para ejecutarlo, también en producción. Crea `uat.superadmin` como superusuario ([seed_assets_uat.py:353](../../app/assets/management/commands/seed_assets_uat.py#L353)) e imprime el token de captura en stdout ([seed_assets_uat.py:945](../../app/assets/management/commands/seed_assets_uat.py#L945)).
12. **Reportes cargados enteros en memoria.** El reporte de consumibles convierte todos los movimientos en lista antes de paginar ([views.py:1622](../../app/assets/views.py#L1622)), y lo mismo hacen la conciliación ([views.py:1665](../../app/assets/views.py#L1665)) y el reporte de activos ([reports.py:126](../../app/assets/reports.py#L126)).
13. **Ajustes anteriores a la migración 0002.** `direction` es nullable. Un ajuste guardado antes de esa migración no cuenta en la conciliación y aparecería como diferencia (sin confirmar que existan datos así).
14. **Fotos posiblemente públicas.** En producción, `MEDIA_URL` es `/static/media/` ([app/app/settings.py:162](../../app/app/settings.py#L162)). Las fotos de activos podrían servirse sin autenticación (sin confirmar en la config de nginx).
15. **El ticket del autoescaneo viaja sin cifrar.** Producción no tiene HTTPS, así que el ticket va en claro en el archivo descargado y en la captura. Lo limita que es de un solo uso, vence a los 30 minutos y solo escribe la ficha técnica de ese activo con serial coincidente.
16. **La verificación por serial confía en el cliente.** El script reporta el serial; un usuario que arme el JSON a mano con el serial registrado puede escribir datos técnicos falsos, aunque solo en la ficha de su propio equipo.
17. **Hábito de ignorar SmartScreen.** El flujo pide al usuario elegir "Ejecutar de todas formas" con un `.cmd` descargado. Conviene firmar el script o distribuir un agente firmado si el autoescaneo se usa a gran escala.
18. **El software hereda los riesgos de la captura (P-18).** Los riesgos 1, 15 y 16 también aplican a la lista de software: un token de captura puede reemplazar la lista de otro equipo en los mismos casos que su ficha técnica, la lista viaja sin cifrar y un usuario puede enviar una lista falsa de su propio equipo.
19. **Nombres de programas sin filtro en la auditoría.** `AssetAuditLog.after.software` guarda hasta 50 nombres agregados y quitados. Hoy no se filtra porque la tarjeta Audit del detalle solo muestra acción, fecha, usuario, dispositivo y motivo, y ningún export incluye `before` ni `after`; una pantalla futura debe pasar por `visible_changed_fields` o un filtro equivalente.

## Sin confirmar

- Que `vehicle_list` falle en ejecución con vehículos sin `VehicleDetail` (riesgo 5).
- Que existan movimientos de ajuste con `direction` nulo en datos reales (riesgo 13).
- Que nginx sirva `/static/media/assets/photos/` sin autenticación (riesgo 14).
- Si hay otro agente Windows, distinto de `capture-agent.cmd`, llamando a `/assets/api/capture/` en producción.
- Si la ausencia de auditoría para denegaciones a nivel de vista es intencional (diferencia con F0 §1).
