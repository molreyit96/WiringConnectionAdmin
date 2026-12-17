# Inventario de activos (`assets`)

> Generado a partir del código de la rama feature/asset-inventory (commit 909a582), 2026-12-16. El código prevalece si hay diferencias.

## Propósito

Inventario de la empresa: activos con número de serie (computadores, tablets, periféricos, mobiliario), uniformes como unidades individuales, vehículos y consumibles de instalación controlados por lote y proveedor. Cubre catálogos (categorías, bodegas, proveedores, materiales), el ciclo de vida del activo (alta, edición, foto, ficha técnica, movimientos entre bodegas, descontinuación y baja), asignaciones a empleados (asignar, devolver, reasignar y la pantalla My Assets), la captura técnica por un agente Windows externo, el permiso de costo y la auditoría. Las rutas se montan en `/assets/` ([app/app/urls.py:215](../../app/app/urls.py#L215)), con `app_name='assets'` ([app/assets/urls.py:5](../../app/assets/urls.py#L5)). La interfaz está en inglés.

## Arquitectura del módulo

| Capa | Archivo | Responsabilidad |
|---|---|---|
| Permisos | [app/assets/permissions.py:6](../../app/assets/permissions.py#L6) | Resuelve el `Employee` activo del usuario (`get_employee`) y los predicados `can_*`. No usa grupos de Django. |
| Lecturas | [app/assets/selectors.py:48](../../app/assets/selectors.py#L48) | Querysets filtrados por rol y localización. Sin permiso de costo se aplica `defer()` a los campos de costo ([app/assets/selectors.py:52](../../app/assets/selectors.py#L52), [app/assets/selectors.py:395](../../app/assets/selectors.py#L395)). |
| Mutaciones | [app/assets/services.py:312](../../app/assets/services.py#L312) | Cada servicio recibe `(user, ..., request=None)`, valida permisos con `_assert_*`, usa `transaction.atomic`, escribe `AssetAuditLog` con `write_audit` ([app/assets/services.py:72](../../app/assets/services.py#L72)) y crea `AssetVersion` ([app/assets/services.py:274](../../app/assets/services.py#L274)) y `WarehouseMovement` ([app/assets/services.py:286](../../app/assets/services.py#L286)) cuando aplica. |
| Errores | [app/assets/services.py:35](../../app/assets/services.py#L35) | `AssetServiceError`, `AssetValidationError` y `AssetPermissionDenied`. `_deny` audita con `action='denied'` y lanza la excepción ([app/assets/services.py:98](../../app/assets/services.py#L98)). |
| Vistas | [app/assets/views.py:42](../../app/assets/views.py#L42) | Vistas de función. Cada una comprueba el permiso con `PermissionDenied` (403) antes de llamar al servicio, y muestra en el formulario los errores `AssetServiceError`. |
| Formularios | [app/assets/forms.py:22](../../app/assets/forms.py#L22) | Quitan los campos de costo cuando `can_manage_cost=False` ([app/assets/forms.py:125](../../app/assets/forms.py#L125)) y limitan las localizaciones y proyectos del manager ([app/assets/forms.py:180](../../app/assets/forms.py#L180)). |
| Reportes | [app/assets/reports.py:50](../../app/assets/reports.py#L50) | CSV, Excel (xlwt) y PDF (reportlab) de activos y consumibles, más el PDF de la ficha técnica ([app/assets/reports.py:508](../../app/assets/reports.py#L508)). |
| Admin Django | [app/assets/admin.py:1](../../app/assets/admin.py#L1) | No registra ningún modelo. |
| Migraciones | [app/assets/migrations/0001_initial.py:13](../../app/assets/migrations/0001_initial.py#L13) | Depende de `workOrder.0117_employee_is_asset_cost_manager`. `0002` añade `ConsumableMovement.direction` como campo nullable ([app/assets/migrations/0002_consumablemovement_direction.py:13](../../app/assets/migrations/0002_consumablemovement_direction.py#L13)). `0003_seed_catalogs` siembra los catálogos base: 7 categorías (`COMPUTER`, `TABLET`, `PERIPHERAL`, `FURNITURE`, `UNIFORM`, `VEHICLE`, `OTHER`) y las bodegas `CENTRAL` y `DISCONTINUED` (hija de la central). Usa `get_or_create` por `code`, no pisa ediciones y, si ya hay una central activa, la reutiliza en lugar de crear `CENTRAL` ([app/assets/migrations/0003_seed_catalogs.py:15](../../app/assets/migrations/0003_seed_catalogs.py#L15)). |
| Datos UAT | [app/assets/management/commands/seed_assets_uat.py:332](../../app/assets/management/commands/seed_assets_uat.py#L332) | Seed idempotente con datos de prueba (no catálogos productivos). Reutiliza la bodega central activa si existe; solo crea `UAT-CENTRAL` cuando no hay ninguna. Sin `--confirm` no escribe nada ([app/assets/management/commands/seed_assets_uat.py:354](../../app/assets/management/commands/seed_assets_uat.py#L354)). |
| Tests | [app/assets/tests.py:32](../../app/assets/tests.py#L32) | 9 clases y 99 tests (modelos, servicios, vistas, reportes, captura, uniformes y vehículos, consumibles). [app/assets/tests_uat_seed.py:23](../../app/assets/tests_uat_seed.py#L23) tiene 2 tests más y [app/assets/tests_catalog_seed.py](../../app/assets/tests_catalog_seed.py) 4 sobre la migración de catálogos. Cada `setUp` de `tests.py` llama a `reset_seeded_catalogs()` para no depender de los catálogos sembrados. |

Templates en `app/templates/assets/`. El layout base es [base_assets.html](../../app/templates/assets/base_assets.html) y la paginación está en [_pagination.html](../../app/templates/assets/_pagination.html). El menú lateral está en [app/templates/partials/sidebar.html:56](../../app/templates/partials/sidebar.html#L56) y solo controla lo que se ve (ver Roles).

## Pantallas

Abreviaturas de rol, calculadas en servidor con permissions.py:
- **Admin**: `can_manage_assets` ([app/assets/permissions.py:50](../../app/assets/permissions.py#L50)). Súper admin, admin o `is_staff`, siempre que no sea read-only.
- **Asig**: `can_assign_assets` ([app/assets/permissions.py:54](../../app/assets/permissions.py#L54)). Admin o manager, sin read-only.
- **Ver**: `can_view_assets` ([app/assets/permissions.py:58](../../app/assets/permissions.py#L58)). Cualquier `Employee` activo, o staff.
- **Rep**: `can_view_reports` ([app/assets/permissions.py:63](../../app/assets/permissions.py#L63)). Admin, manager o supervisor, sin read-only.
- **CV**: `can_view_consumables` ([app/assets/permissions.py:97](../../app/assets/permissions.py#L97)). Admin, manager o supervisor; aquí read-only no excluye.
- **CO**: `can_operate_consumables` ([app/assets/permissions.py:101](../../app/assets/permissions.py#L101)). Admin o manager, sin read-only.
- **Cat**: `can_manage_catalog` ([app/assets/permissions.py:46](../../app/assets/permissions.py#L46)). Igual que Admin.

Todas las vistas, salvo `api_capture`, llevan `@login_required(login_url='/home/')`.

### Dashboard, categorías y bodegas

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/` | [dashboard](../../app/assets/views.py#L53) | `dashboard.html` | GET | Ver |
| `/assets/categories/` | [category_list](../../app/assets/views.py#L70) | `category_list.html` | GET | Admin |
| `/assets/categories/new/` | [category_create](../../app/assets/views.py#L78) | `category_form.html` | GET, POST | Admin |
| `/assets/categories/<id>/edit/` | [category_update](../../app/assets/views.py#L94) | `category_form.html` | GET, POST | Admin |
| `/assets/categories/<id>/toggle/` | [category_toggle](../../app/assets/views.py#L112) | (redirect) | POST | Admin |
| `/assets/warehouses/` | [warehouse_list](../../app/assets/views.py#L124) | `warehouse_list.html` | GET | Admin |
| `/assets/warehouses/new/` | [warehouse_create](../../app/assets/views.py#L132) | `warehouse_form.html` | GET, POST | Admin |
| `/assets/warehouses/<id>/edit/` | [warehouse_update](../../app/assets/views.py#L148) | `warehouse_form.html` | GET, POST | Admin |
| `/assets/warehouses/<id>/toggle/` | [warehouse_toggle](../../app/assets/views.py#L166) | (redirect) | POST | Admin |

### Activos

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/assets/` | [asset_list](../../app/assets/views.py#L178) | `asset_list.html` | GET | Ver, con alcance por selector |
| `/assets/assets/new/` | [asset_create](../../app/assets/views.py#L215) | `asset_form.html` | GET, POST | Admin; los campos de costo solo aparecen con `can_view_cost` |
| `/assets/assets/<id>/` | [asset_detail](../../app/assets/views.py#L271) | `asset_detail.html` | GET; POST guarda la ficha técnica | GET: Ver si `can_view_asset`. POST: Admin, solo en computador o tablet ([app/assets/views.py:287](../../app/assets/views.py#L287)) |
| `/assets/assets/<id>/edit/` | [asset_update](../../app/assets/views.py#L238) | `asset_form.html` | GET, POST | Admin |
| `/assets/assets/<id>/photo/` | [asset_photo_add](../../app/assets/views.py#L354) | `asset_photo_form.html` | GET, POST | Admin |
| `/assets/assets/<id>/technical/pdf/` | [asset_technical_pdf](../../app/assets/views.py#L338) | (PDF) | GET | Ver si `can_view_asset`; solo computador o tablet |
| `/assets/assets/<id>/move/` | [asset_move](../../app/assets/views.py#L378) | `asset_move_form.html` | GET, POST | Admin |
| `/assets/assets/<id>/discontinue/` | [asset_discontinue](../../app/assets/views.py#L403) | `asset_move_form.html` | GET, POST | Admin |

### Asignaciones y My Assets

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/assets/<id>/assign/` | [assign_asset](../../app/assets/views.py#L428) | `assignment_form.html` | GET, POST | Asig, y además `can_view_asset` |
| `/assets/assignments/` (`?scope=active\|history\|pending`) | [assignment_list](../../app/assets/views.py#L462) | `assignment_list.html` | GET | Ver, con alcance por selector |
| `/assets/assignments/<id>/return/` | [assignment_return](../../app/assets/views.py#L495) | `return_form.html` | GET, POST | Asig, y además `can_access_location` |
| `/assets/assignments/<id>/reassign/` | [assignment_reassign](../../app/assets/views.py#L529) | `assignment_form.html` | GET, POST | Asig, y además `can_access_location` |
| `/assets/my-assets/` | [my_assets](../../app/assets/views.py#L562) | `my_assets.html` | GET | Cualquier usuario autenticado; sin `Employee` la lista sale vacía |

### Uniformes y vehículos

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/uniforms/` | [uniform_list](../../app/assets/views.py#L791) | `uniform_list.html` | GET | Ver |
| `/assets/uniforms/new/` | [uniform_create](../../app/assets/views.py#L820) | `asset_form.html` | GET, POST | Admin |
| `/assets/uniforms/assignments/<id>/replace/` | [uniform_replace](../../app/assets/views.py#L847) | `uniform_replace_form.html` | GET, POST | Asig, y además `can_access_location` |
| `/assets/vehicles/` (`?due=<días>`) | [vehicle_list](../../app/assets/views.py#L892) | `vehicle_list.html` | GET | Ver |
| `/assets/vehicles/new/` | [vehicle_create](../../app/assets/views.py#L928) | `asset_form.html` | GET, POST | Admin |
| `/assets/vehicles/<id>/sheet/` | [vehicle_update](../../app/assets/views.py#L972) | `asset_form.html` | GET, POST | Admin |
| `/assets/vehicles/<id>/assign/` | [vehicle_assign](../../app/assets/views.py#L1002) | `assignment_form.html` | GET, POST | Asig, y además `can_view_asset` |
| `/assets/vehicles/assignments/<id>/return/` | [vehicle_return](../../app/assets/views.py#L1043) | `return_form.html` | GET, POST | Asig, y además `can_access_location` |

### Proveedores y consumibles

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/providers/` | [provider_list](../../app/assets/views.py#L1117) | `provider_list.html` | GET | Cat |
| `/assets/providers/new/` | [provider_create](../../app/assets/views.py#L1127) | `provider_form.html` | GET, POST | Cat |
| `/assets/providers/<id>/edit/` | [provider_update](../../app/assets/views.py#L1143) | `provider_form.html` | GET, POST | Cat |
| `/assets/providers/<id>/toggle/` | [provider_toggle](../../app/assets/views.py#L1161) | (redirect) | POST | Cat |
| `/assets/consumables/materials/` | [consumable_material_list](../../app/assets/views.py#L1173) | `consumable_material_list.html` | GET | Cat |
| `/assets/consumables/materials/new/` | [consumable_material_create](../../app/assets/views.py#L1186) | `consumable_material_form.html` | GET, POST | Cat |
| `/assets/consumables/materials/<id>/edit/` | [consumable_material_update](../../app/assets/views.py#L1206) | `consumable_material_form.html` | GET, POST | Cat |
| `/assets/consumables/materials/<id>/toggle/` | [consumable_material_toggle](../../app/assets/views.py#L1229) | (redirect) | POST | Cat |
| `/assets/consumables/` | [consumable_lot_list](../../app/assets/views.py#L1252) | `consumable_lot_list.html` | GET | CV |
| `/assets/consumables/lots/<id>/` | [consumable_lot_detail](../../app/assets/views.py#L1281) | `consumable_lot_detail.html` | GET | CV, con alcance por selector |
| `/assets/consumables/receive/` | [consumable_receive](../../app/assets/views.py#L1307) | `consumable_operation_form.html` | GET, POST | CO |
| `/assets/consumables/lots/<id>/consume/` | [consumable_consume](../../app/assets/views.py#L1335) | `consumable_operation_form.html` | GET, POST | CO, con alcance por selector |
| `/assets/consumables/lots/<id>/return/` | [consumable_return](../../app/assets/views.py#L1369) | `consumable_operation_form.html` | GET, POST | CO, con alcance por selector |
| `/assets/consumables/lots/<id>/adjust/` | [consumable_adjust](../../app/assets/views.py#L1403) | `consumable_operation_form.html` | GET, POST | CO, con alcance por selector |
| `/assets/consumables/reconciliation/` | [consumable_reconciliation](../../app/assets/views.py#L1483) | `consumable_reconciliation.html` | GET | CV |
| `/assets/consumables/report/` | [consumable_report](../../app/assets/views.py#L1458) | `consumable_report.html` | GET | CV |
| `/assets/consumables/lots/export/` (`/excel/`, `/pdf/`) | [consumable_lot_export](../../app/assets/views.py#L1523), [excel](../../app/assets/views.py#L1535), [pdf](../../app/assets/views.py#L1547) | (CSV, XLS o PDF) | GET | CV |
| `/assets/consumables/report/export/` (`/excel/`, `/pdf/`) | [consumable_report_export](../../app/assets/views.py#L1559), [excel](../../app/assets/views.py#L1570), [pdf](../../app/assets/views.py#L1581) | (CSV, XLS o PDF) | GET | CV |

### Reportes, captura y costo

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/assets/reports/` | [report_list](../../app/assets/views.py#L603) | `report_list.html` | GET | Rep |
| `/assets/reports/export/` (`/excel/`, `/pdf/`) | [report_export](../../app/assets/views.py#L623), [excel](../../app/assets/views.py#L634), [pdf](../../app/assets/views.py#L647) | (CSV, XLS o PDF) | GET | Rep |
| `/assets/api/capture/` | [api_capture](../../app/assets/views.py#L669) | (JSON) | POST, sin CSRF | Token Bearer de `CaptureDevice`, sin sesión |
| `/assets/capture-devices/` | [capture_device_list](../../app/assets/views.py#L746) | `capture_device_list.html` | GET; POST emite un token | Admin |
| `/assets/capture-devices/<id>/revoke/` | [capture_device_revoke](../../app/assets/views.py#L779) | (redirect) | POST | Admin |
| `/assets/cost-managers/` | [cost_manager_list](../../app/assets/views.py#L575) | `cost_manager_list.html` | GET | Admin |
| `/assets/cost-managers/<id>/toggle/` | [cost_manager_toggle](../../app/assets/views.py#L584) | (redirect) | POST | Admin |

En total hay 61 rutas ([app/assets/urls.py:8](../../app/assets/urls.py#L8) a [app/assets/urls.py:68](../../app/assets/urls.py#L68)).

## Modelos

Todos están en `app/assets/models.py`.

| Modelo | Definición | Campos clave | Notas |
|---|---|---|---|
| `AssetCategory` | [models.py:98](../../app/assets/models.py#L98) | `code` único, `kind` (computer, tablet, peripheral, furniture, uniform, vehicle, other), `requires_serial`, `requires_inventory_number`, `requires_technical_sheet` | `kind` decide qué ficha se usa. `requires_technical_sheet` no se valida en ningún servicio. |
| `Warehouse` | [models.py:117](../../app/assets/models.py#L117) | `code` único, `warehouse_type` (central, secondary, discontinued), `parent` (FK a sí misma), `is_central` | `uniq_active_central_warehouse`: una sola bodega central activa ([models.py:136](../../app/assets/models.py#L136)). No se relaciona con `Locations`. |
| `Asset` | [models.py:147](../../app/assets/models.py#L147) | `category` y `current_warehouse` (PROTECT), `serial_number`, `inventory_number`, `status` (available, assigned, discontinued, retired, maintenance), campos de costo `acquisition_cost`, `purchase_date`, `supplier`, `replacement_cost`, `cost_updated_*` | Serial e inventario son únicos cuando no están vacíos ([models.py:211](../../app/assets/models.py#L211), [models.py:216](../../app/assets/models.py#L216)). Los costos deben ser ≥ 0 ([models.py:221](../../app/assets/models.py#L221)). |
| `AssetPhoto` | [models.py:235](../../app/assets/models.py#L235) | `image` en `assets/photos/`, `is_primary` | Una sola foto principal por activo ([models.py:251](../../app/assets/models.py#L251)). |
| `ComputerAssetDetail` | [models.py:262](../../app/assets/models.py#L262) | Relación 1:1 con `Asset` (CASCADE), OS, CPU, RAM, `disks` y `mac_addresses` (JSON), `capture_source`, `captured_at`, `received_at`, `raw_payload` | Se crea vacía al dar de alta un computador o tablet ([services.py:484](../../app/assets/services.py#L484)). |
| `VehicleDetail` | [models.py:302](../../app/assets/models.py#L302) | `license_plate` y `vin` únicos ([models.py:308](../../app/assets/models.py#L308)), `mileage`, `soat_*`, `technomechanical_*`, `insurance_*` | Sin adjuntos de documentos. |
| `UniformDetail` | [models.py:340](../../app/assets/models.py#L340) | `uniform_code` único ([models.py:346](../../app/assets/models.py#L346)), `garment_type`, `size`, `lot_code`, `replaces_uniform` (FK a sí misma) | Cada prenda es un `Asset`. |
| `AssetVersion` | [models.py:366](../../app/assets/models.py#L366) | `version_number`, `snapshot`, `changed_fields`, `source` (manual, agent, upgrade, import) | `version_number` es único por activo ([models.py:387](../../app/assets/models.py#L387)). El snapshot no incluye costos ([services.py:165](../../app/assets/services.py#L165)). |
| `AssetAssignment` | [models.py:400](../../app/assets/models.py#L400) | `asset`, `employee` y `location` (PROTECT), `assigned_at`, `returned_at`, `return_reason`, `final_status` | Una sola asignación activa por activo, es decir con `returned_at` nulo ([models.py:439](../../app/assets/models.py#L439)). |
| `WarehouseMovement` | [models.py:455](../../app/assets/models.py#L455) | `from_warehouse`, `to_warehouse`, `movement_type` (entry, exit, transfer, discontinuation, retirement, return), `reason` | Kardex del activo. |
| `Provider` | [models.py:497](../../app/assets/models.py#L497) | `code` único, `vendor` y `subcontractor` opcionales (SET_NULL) | Proveedor de consumibles. |
| `ConsumableMaterial` | [models.py:526](../../app/assets/models.py#L526) | `code` único, `unit_of_measure`, `ownership` (company, third_party), `minimum_stock` | `minimum_stock` ≥ 0 ([models.py:543](../../app/assets/models.py#L543)). |
| `ConsumableLot` | [models.py:553](../../app/assets/models.py#L553) | `material`, `lot_code`, `warehouse`, `provider`, `project` (FK `workOrder`, SET_NULL), `quantity_received`, `quantity_on_hand`, `unit_cost` | Único por (material, lote, bodega, proveedor) ([models.py:592](../../app/assets/models.py#L592)). Las cantidades deben ser ≥ 0 ([models.py:596](../../app/assets/models.py#L596)). |
| `ConsumableMovement` | [models.py:610](../../app/assets/models.py#L610) | `movement_type` (receipt, consumption, return, adjustment), `direction` (increase, decrease, nullable), `quantity`, `employee`, `project`, `provider` | `quantity` > 0 ([models.py:666](../../app/assets/models.py#L666)). |
| `CaptureDevice` | [models.py:680](../../app/assets/models.py#L680) | `user` (PROTECT), `device_identifier` único, `token_hash` único (SHA-256), `is_active`, `last_seen_at`, `revoked_at` | El token en claro no se guarda. |
| `AssetAuditLog` | [models.py:705](../../app/assets/models.py#L705) | `entity_type`, `entity_id` (texto), `action`, `before` y `after` (JSON), `reason`, `user`, `capture_device`, `ip_address`, `user_agent` | Índices en (entity_type, entity_id), created_at y user ([models.py:731](../../app/assets/models.py#L731)). Las categorías se auditan con `entity_type='asset'` ([services.py:320](../../app/assets/services.py#L320)). |

Modelos externos que se usan: `Employee`, `Locations`, `employeeLocation`, `vendor`, `subcontractor` y `workOrder` ([models.py:5](../../app/assets/models.py#L5)). El flag `Employee.is_asset_cost_manager` está en [app/workOrder/models.py:74](../../app/workOrder/models.py#L74).

## Roles con acceso

Base de cálculo:
- `get_employee` devuelve el `Employee` activo enlazado al usuario ([permissions.py:6](../../app/assets/permissions.py#L6)).
- `is_admin` es súper admin, admin o **`User.is_staff`**, aunque el usuario no tenga `Employee` ([permissions.py:16](../../app/assets/permissions.py#L16)).

| Acción (servidor) | Súper admin / Admin | Admin read-only | Manager | Supervisor | Empleado sin flags | Staff sin Employee |
|---|---|---|---|---|---|---|
| Ver dashboard, activos, uniformes, vehículos y asignaciones | Todo | Todo | Asignados en su `Location` y disponibles en la bodega central | Igual que manager | Solo sus asignaciones activas ([selectors.py:79](../../app/assets/selectors.py#L79)) | Todo |
| Catálogos, alta, edición, movimientos, descontinuación, fotos y ficha técnica | Sí | No | No | No | No | Sí |
| Asignar, devolver, reasignar y reponer uniforme | Sí | No | Solo en su `Location` exacta y desde la bodega central ([services.py:766](../../app/assets/services.py#L766), [services.py:780](../../app/assets/services.py#L780)) | No | No | Sí |
| Devolver como descontinuado o retirado | Sí | No | No ([services.py:860](../../app/assets/services.py#L860)) | No | No | Sí |
| Ver y editar costo (`can_view_cost`) | Solo con `is_asset_cost_manager` ([permissions.py:36](../../app/assets/permissions.py#L36)) | No | No | No | No | No, porque exige `Employee` |
| Otorgar el flag de costo | Sí, cualquier admin, también a sí mismo ([services.py:1041](../../app/assets/services.py#L1041)) | No | No | No | No | Sí |
| Ver consumibles | Todo | Todo | Lotes cuyo proyecto está en su `Location` ([selectors.py:381](../../app/assets/selectors.py#L381)) | Igual que manager | No | Todo |
| Operar consumibles (recepción, consumo, devolución, ajuste) | Sí | No | Solo en proyectos de su `Location` ([services.py:2071](../../app/assets/services.py#L2071)) | No | No | Sí |
| Proveedores y materiales | Sí | No | No | No | No | Sí |
| Reportes y exportaciones de activos | Todo, con costo si tiene el flag | No ([permissions.py:63](../../app/assets/permissions.py#L63)) | Su alcance, sin costo | Su alcance, sin costo | No | Todo, sin costo |
| Dispositivos de captura y cost managers | Sí | No | No | No | No | Sí |
| My Assets | Propias | Propias | Propias | Propias | Propias | Lista vacía |

Control en servidor y control visual:
- **Servidor**: cada vista llama a un `_require_*` o a `can_*` ([views.py:42](../../app/assets/views.py#L42), [views.py:1084](../../app/assets/views.py#L1084)), y los servicios vuelven a comprobar con `_assert_*`. Un manager queda restringido aunque también sea admin, porque los servicios evalúan `is_manager` sin excluir a los admins ([services.py:766](../../app/assets/services.py#L766)).
- **Visual**: el sidebar muestra u oculta enlaces según los flags de `emp` ([sidebar.html:70](../../app/templates/partials/sidebar.html#L70), [sidebar.html:85](../../app/templates/partials/sidebar.html#L85), [sidebar.html:102](../../app/templates/partials/sidebar.html#L102)). No tiene en cuenta `is_read_only`, así que un admin read-only ve Setup y Reports y recibe 403 al entrar. Los botones de los templates dependen de `can_manage`, `can_assign` y `can_view_cost`, que calcula la vista.
- **Costo**: los formularios quitan los campos de costo. Los selectores los difieren con `defer()` y los templates y reportes los muestran solo con `can_view_cost` ([reports.py:125](../../app/assets/reports.py#L125), [asset_detail.html:120](../../app/templates/assets/asset_detail.html#L120)).

## Reglas de negocio

### Categorías y bodegas
- El código de categoría y el de bodega son únicos; un `IntegrityError` se traduce en un mensaje ([services.py:328](../../app/assets/services.py#L328)).
- Una bodega no puede ser su propio padre ([services.py:397](../../app/assets/services.py#L397)).
- No se puede desactivar una bodega que todavía tiene activos activos ([services.py:399](../../app/assets/services.py#L399)).
- Hay una sola bodega central activa (constraint en [models.py:136](../../app/assets/models.py#L136)).

### Activos
- Todo activo nuevo nace `available` en la bodega central ([services.py:441](../../app/assets/services.py#L441)). El formulario repite esta validación ([forms.py:144](../../app/assets/forms.py#L144)).
- La categoría y la bodega deben estar activas. El serial y el número de inventario son obligatorios cuando la categoría lo exige ([services.py:262](../../app/assets/services.py#L262)).
- Al crear un activo se registran un movimiento `entry`, la versión 1 y una auditoría `create` ([services.py:481](../../app/assets/services.py#L481)).
- Si un usuario sin `can_view_cost` envía costos, se audita la denegación y se lanza un error ([services.py:449](../../app/assets/services.py#L449), [services.py:519](../../app/assets/services.py#L519)).
- Todo cambio de costo genera una auditoría adicional `cost/cost_change` ([services.py:603](../../app/assets/services.py#L603)).
- Cambiar la bodega desde el formulario de edición requiere que el activo no tenga una asignación activa. Genera un movimiento `transfer` ([services.py:540](../../app/assets/services.py#L540)).
- La foto principal se reemplaza: al marcar una nueva, la anterior se desmarca ([services.py:635](../../app/assets/services.py#L635)).
- Para mover un activo hace falta un motivo, un destino distinto al actual y que no tenga asignación activa ([services.py:658](../../app/assets/services.py#L658)).
  - `discontinuation` y `retirement` solo pueden ir a una bodega de tipo `discontinued`, y ningún otro tipo de movimiento puede ir a una de ellas ([services.py:213](../../app/assets/services.py#L213)).
  - `return` deja el activo en `available` ([services.py:687](../../app/assets/services.py#L687)).
- Un activo que ya está descontinuado o retirado no puede volver a descontinuarse ni retirarse ([services.py:668](../../app/assets/services.py#L668)).
- La ficha técnica manual solo aplica a computador o tablet. Crea una versión y una auditoría únicamente si algo cambió ([services.py:1449](../../app/assets/services.py#L1449)).

### Asignaciones
- Solo se asignan activos activos y `available` que no tengan otra asignación activa. La comprobación se hace con `select_for_update` ([services.py:792](../../app/assets/services.py#L792)).
- La localización debe estar activa. Por defecto es `Employee.Location`, y también se acepta una de `employeeLocation` ([services.py:244](../../app/assets/services.py#L244)).
- El empleado debe estar activo ([services.py:764](../../app/assets/services.py#L764)).
- Al asignar, el activo pasa a `assigned` y se registra un movimiento `exit` desde su bodega ([services.py:809](../../app/assets/services.py#L809)).
- Para devolver hace falta un motivo. `returned_at` no puede ser anterior a `assigned_at` ([services.py:239](../../app/assets/services.py#L239)).
  - El estado final puede ser available, maintenance, discontinued o retired.
  - Descontinuar o retirar en la devolución exige ser admin y una bodega de tipo `discontinued` ([services.py:227](../../app/assets/services.py#L227)).
- La reasignación cierra la asignación activa con `final_status='assigned'` y crea la nueva en la misma transacción ([services.py:1004](../../app/assets/services.py#L1004)). No genera `WarehouseMovement`.
- "Pending returns" lista asignaciones activas de empleados inactivos. `termination_date` es texto y se interpreta con varios formatos; si no se puede leer se muestra "No valid date" ([selectors.py:29](../../app/assets/selectors.py#L29), [views.py:479](../../app/assets/views.py#L479)).

### Uniformes
- Una prenda es un `Asset` de categoría `uniform` con `UniformDetail`. Exige código, tipo, talla y lote ([services.py:1543](../../app/assets/services.py#L1543)).
- La reposición devuelve la prenda anterior como `available` en su bodega y asigna la nueva al mismo empleado y localización. Enlaza `replaces_uniform` y audita la acción `replacement` ([services.py:1637](../../app/assets/services.py#L1637), [services.py:1686](../../app/assets/services.py#L1686)).

### Vehículos
- Placa y VIN son obligatorios, se guardan en mayúsculas y son únicos ([services.py:1732](../../app/assets/services.py#L1732)).
- El kilometraje nunca puede bajar: ni al editar, ni al asignar (kilometraje inicial), ni al devolver (kilometraje final) ([services.py:1827](../../app/assets/services.py#L1827), [services.py:1895](../../app/assets/services.py#L1895), [services.py:1951](../../app/assets/services.py#L1951)).
- Alertas de documentos (SOAT, revisión tecnomecánica, seguro):
  - Estado `expired` si ya venció, `due` si vence en 30 días o menos, `ok` en otro caso ([selectors.py:342](../../app/assets/selectors.py#L342)).
  - El listado se puede filtrar con `?due=N` ([selectors.py:328](../../app/assets/selectors.py#L328)).

### Consumibles
- La recepción suma al lote existente (material, lote, bodega, proveedor) o crea uno nuevo ([services.py:2261](../../app/assets/services.py#L2261)).
  - Un lote que ya tiene proyecto no acepta un proyecto distinto ([services.py:2311](../../app/assets/services.py#L2311)).
  - Si se informa `unit_cost`, sobrescribe el costo del lote ([services.py:2321](../../app/assets/services.py#L2321)).
  - Para un manager el proyecto es obligatorio ([services.py:2275](../../app/assets/services.py#L2275)).
- El consumo exige proyecto, que debe ser el mismo del lote si este tiene uno, y un empleado responsable activo. No puede superar el saldo ([services.py:2384](../../app/assets/services.py#L2384), [services.py:2397](../../app/assets/services.py#L2397)).
- La devolución suma al saldo del lote ([services.py:2452](../../app/assets/services.py#L2452)).
- El ajuste exige dirección y motivo. Un ajuste `decrease` no puede superar el saldo ([services.py:2509](../../app/assets/services.py#L2509)).
- Todas las operaciones de saldo bloquean el lote con `select_for_update(of=('self',))` y auditan el lote con su estado antes y después.
- La conciliación calcula: esperado = recepciones + devoluciones + ajustes de aumento − consumos − ajustes de disminución, y lo compara con `quantity_on_hand` ([views.py:1490](../../app/assets/views.py#L1490), [selectors.py:437](../../app/assets/selectors.py#L437)).
- El stock bajo se define como `quantity_on_hand` ≤ `material.minimum_stock` ([selectors.py:422](../../app/assets/selectors.py#L422)).

### Costo y auditoría
- `set_cost_manager` solo acepta como destino a un admin o súper admin activo y no read-only ([services.py:1043](../../app/assets/services.py#L1043)).
- La auditoría guarda la IP: toma `X-Forwarded-For` si viene, y si no `REMOTE_ADDR`. También guarda el user agent ([services.py:61](../../app/assets/services.py#L61)).

## Endpoint de captura

`POST /assets/api/capture/`, sin CSRF y solo por POST ([views.py:667](../../app/assets/views.py#L667)).

- **Autenticación**: cabecera `Authorization: Bearer <token>` ([views.py:659](../../app/assets/views.py#L659)).
  - El token se busca por su SHA-256 ([services.py:1096](../../app/assets/services.py#L1096)) entre dispositivos activos, no revocados y con usuario activo. Cada uso actualiza `last_seen_at` ([services.py:1272](../../app/assets/services.py#L1272)).
  - Los tokens se emiten desde `/assets/capture-devices/` con `secrets.token_urlsafe(32)` y se muestran una sola vez ([services.py:1219](../../app/assets/services.py#L1219)).
- **Cuerpo**: `Content-Type: application/json` y un objeto JSON.
  - Campos permitidos: `asset_id`, `serial_number`, `hostname`, `os_name`, `os_version`, `architecture`, `processor`, `cores`, `threads`, `ram_total_mb`, `disks[]`, `gpu`, `mac_addresses[]`, `agent_version`, `captured_at` (ISO-8601) ([services.py:1065](../../app/assets/services.py#L1065)).
  - Se rechazan los campos prohibidos (inventario y costos) y cualquier campo desconocido ([services.py:1150](../../app/assets/services.py#L1150)). Ese rechazo se audita como `denied` ([services.py:1293](../../app/assets/services.py#L1293)).
  - Cada campo de texto tiene un largo máximo. Los enteros deben ser ≥ 0 y las listas deben ser listas.
- **Cómo se elige el activo**:
  1. Si viene `asset_id`, se usa ese activo; si no existe, error.
  2. Si no, se busca por `serial_number`.
  3. Si no hay coincidencia, se crea un activo "borrador" en la primera categoría activa de tipo computador o tablet y en la bodega central. Queda `available`, sin número de inventario, y se registra un movimiento `entry` ([services.py:1312](../../app/assets/services.py#L1312) a [services.py:1363](../../app/assets/services.py#L1363)).
  - El activo debe ser computador o tablet ([services.py:1325](../../app/assets/services.py#L1325)).
  - Se sobrescribe `ComputerAssetDetail` con `capture_source='agent'` y se guarda `raw_payload`. Se crean una `AssetVersion` con `source='agent'` y una auditoría `agent_capture` ligada al dispositivo.
- **Respuestas**:

| Código | Caso | Cuerpo |
|---|---|---|
| 201 | Se creó un activo | `asset_id`, `created: true`, `inventory_number`, `status`, `updated_fields`, `missing_fields`, `errors: []`, con `Cache-Control: no-store` ([views.py:729](../../app/assets/views.py#L729)) |
| 200 | Se actualizó un activo | Igual, con `created: false` |
| 401 | Token ausente, inválido o revocado | `error`, `errors` ([views.py:680](../../app/assets/views.py#L680)) |
| 400 | Content-Type incorrecto, JSON inválido, body que no es objeto o validación del servicio | `error`, `errors` |

## Conexión con otros módulos

- **workOrder (catálogos)**: usa `Employee` (roles, `Location`, `termination_date`, `is_asset_cost_manager`), `Locations`, `employeeLocation`, `vendor` y `subcontractor`. Ver [workorder-catalogos.md](workorder-catalogos.md).
- **workOrder (órdenes)**: `ConsumableLot.project` y `ConsumableMovement.project` apuntan a `workOrder`, y el alcance del manager sale de `workOrder.Location` ([views.py:1106](../../app/assets/views.py#L1106)). Ver [workorder-ordenes.md](workorder-ordenes.md).
- **authentication**: las vistas redirigen a `/home/` si no hay sesión, y el menú está en el sidebar compartido. Ver [authentication.md](authentication.md).
- **mobile**: no hay dependencias directas en el código del módulo. Ver [mobile.md](mobile.md).
- **utils**: no usa `utils` (ni tarifas ni email). Ver [utils.md](utils.md).
- **Auth de Django**: `User` aparece en las auditorías (`created_by`, `updated_by`, `assigned_by`, etc.) y en `CaptureDevice.user`. `User.is_staff` cuenta como admin.

## Diferencias con el diseño (docs/assets-inventory)

| Diseño | Código |
|---|---|
| Todo intento denegado se registra como `denied` ([03:45](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | Las vistas devuelven 403 antes de llamar al servicio ([views.py:42](../../app/assets/views.py#L42)), así que los intentos desde la UI de usuarios sin rol no se auditan. Los `_deny` que ocurren dentro de `transaction.atomic` se revierten (ver Riesgos). |
| El flag de costo lo asigna quien administra roles, desde el formulario de empleado ([02:465](../assets-inventory/F0/02-modelo-datos.md)) | Se gestiona solo en `/assets/cost-managers/`, y puede hacerlo cualquier admin del módulo. No aparece en ningún formulario de `workOrder`. |
| Read-only/RRHH: lectura y reportes "según permiso, sin costo" ([03:31](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | `can_view_reports` excluye a todo read-only. Un read-only sin otros flags se trata como empleado común. |
| Usuario final: "solo My Assets" (F5 manual, [manual:46](../assets-inventory/F5/manual-usuario-por-rol.md)) | Cualquier `Employee` puede abrir el dashboard y los listados de activos, uniformes, vehículos y asignaciones, filtrados a sus asignaciones activas. El sidebar le muestra Assets, Uniforms y Vehicles. |
| Manager y supervisor ven "su localización exacta" ([03:12](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | Además ven todos los activos `available` de la bodega central ([selectors.py:77](../../app/assets/selectors.py#L77)). |
| Transición `discontinued` → `retired` permitida; `retired` sin salida ([02:490](../assets-inventory/F0/02-modelo-datos.md)) | `move_asset` impide retirar un activo descontinuado ([services.py:668](../../app/assets/services.py#L668)), pero un activo `retired` puede moverse con `return` y volver a `available` ([services.py:687](../../app/assets/services.py#L687)). |
| El borrador del agente se revisa antes de guardarse ([03:99](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | El borrador se guarda de inmediato como `available` en la bodega central y se puede asignar sin número de inventario. |
| Migración `assets.0002_seed_categories_warehouses` ([02:475](../assets-inventory/F0/02-modelo-datos.md)) | `0002` añade `direction`; las semillas de categorías y bodegas están en `0003_seed_catalogs`. Los datos de prueba viven en el comando `seed_assets_uat`. |
| El supervisor "solicita" asignaciones | No existe un flujo de solicitud. |
| Filtro por Location en el listado de activos (wireframe 5.1) y menú con Available, Discontinued y Movements | El listado filtra por categoría, estado, bodega y texto. El filtro por localización solo está en Reports. No hay pantalla de movimientos de activos aparte de la ficha. |
| Documentos de vehículo (P-05) | Solo metadatos y vencimientos, sin adjuntos. |
| Devolución de consumible "al proveedor" ([03:210](../assets-inventory/F0/03-permisos-reglas-flujos.md)) | `return` aumenta el saldo del lote, es decir, se trata como reingreso. |
| Token revocado responde 401/403 (manual F5) | Responde 401. |

## Riesgos

1. **Cualquier dispositivo de captura puede modificar cualquier computador o tablet.** `capture_asset` busca el activo por `asset_id` o serial sin comprobar que esté asignado al usuario del dispositivo ([services.py:1312](../../app/assets/services.py#L1312), [services.py:1322](../../app/assets/services.py#L1322)). Con un token válido se puede sobrescribir la ficha técnica de otro equipo, o crear borradores `available` ilimitados ([services.py:1349](../../app/assets/services.py#L1349)). No hay límite de peticiones y los intentos con token inválido no se auditan ([views.py:672](../../app/assets/views.py#L672)).
2. **Se pierden auditorías `denied`.** `_deny` escribe la auditoría y lanza la excepción. Si esto ocurre dentro de `transaction.atomic`, el rollback borra el registro:
   - en la segunda comprobación de manager de `reassign_asset` ([services.py:990](../../app/assets/services.py#L990));
   - en las denegaciones de `return_assignment` y `assign_asset` cuando se llaman desde `replace_uniform` ([services.py:1667](../../app/assets/services.py#L1667)), `assign_vehicle` ([services.py:1896](../../app/assets/services.py#L1896)) y `return_vehicle` ([services.py:1952](../../app/assets/services.py#L1952)).
3. **Un admin puede darse a sí mismo el permiso de costo.** `set_cost_manager` solo exige `can_manage_assets` y no excluye al propio actor ([services.py:1042](../../app/assets/services.py#L1042)). Además, el guardado y la auditoría no están en la misma transacción ([services.py:1051](../../app/assets/services.py#L1051)).
4. **El costo se difiere, no se elimina.** `defer()` carga el campo de forma diferida cuando alguien lo accede ([selectors.py:53](../../app/assets/selectors.py#L53)). Si un template nuevo o un export olvida comprobar `can_view_cost`, el costo se filtra.
5. **Un admin que también es manager queda limitado como manager** en asignar, devolver, reasignar y consumibles ([services.py:766](../../app/assets/services.py#L766), [services.py:2074](../../app/assets/services.py#L2074)).
6. **La devolución de consumibles no tiene tope** ([services.py:2452](../../app/assets/services.py#L2452)). Puede inflar el saldo por encima de lo recibido y consumido, y la conciliación no lo detecta porque el movimiento `return` entra en la fórmula.
7. **Posible caída en `vehicle_list`.** `AssetForm` permite crear un activo de categoría `vehicle` sin `VehicleDetail` ([forms.py:106](../../app/assets/forms.py#L106)). Después, `vehicle_list` accede a `vehicle.vehicle_detail` sin protección ([views.py:909](../../app/assets/views.py#L909)), lo que probablemente lanza `RelatedObjectDoesNotExist` (sin confirmar en ejecución).
8. **Lotes invisibles para el manager.** Un lote sin proyecto no lo ve ningún manager o supervisor ([selectors.py:381](../../app/assets/selectors.py#L381)).
9. **Auditoría de consumibles sin IP.** Las denegaciones de consumibles no pasan `request`, así que se guardan sin IP ni user agent ([services.py:2049](../../app/assets/services.py#L2049), [services.py:2088](../../app/assets/services.py#L2088)).
10. **La IP de auditoría se puede falsear.** Se confía en `X-Forwarded-For` sin validar que venga de un proxy de confianza ([services.py:64](../../app/assets/services.py#L64)).
11. **Acceso inconsistente del empleado común.** Puede abrir la ficha de un activo que tuvo en el pasado, porque `can_view_asset` usa también asignaciones cerradas ([selectors.py:132](../../app/assets/selectors.py#L132)). Al abrirla ve movimientos, auditoría con nombres de usuario y versiones ([views.py:313](../../app/assets/views.py#L313)).
12. **Servicios de captura sin comprobación de permisos.** `issue_capture_device` y `revoke_capture_device` no verifican permisos y dependen de la vista ([services.py:1204](../../app/assets/services.py#L1204), [services.py:1249](../../app/assets/services.py#L1249)). Esto rompe la regla de capas. Los toggles de proveedor y material y la revocación guardan sin `transaction.atomic` ([services.py:2163](../../app/assets/services.py#L2163)).
13. **Riesgos del seed UAT.** Basta `--confirm` para ejecutarlo, también en producción. Crea `uat.superadmin` como superusuario ([seed_assets_uat.py:374](../../app/assets/management/commands/seed_assets_uat.py#L374)) e imprime el token de captura en stdout ([seed_assets_uat.py:961](../../app/assets/management/commands/seed_assets_uat.py#L961)).
14. **Reportes cargados enteros en memoria.** El reporte de consumibles convierte todos los movimientos en lista antes de paginar ([views.py:1446](../../app/assets/views.py#L1446)), y lo mismo hacen la conciliación ([views.py:1489](../../app/assets/views.py#L1489)) y el reporte de activos ([reports.py:126](../../app/assets/reports.py#L126)).
15. **Ajustes anteriores a la migración 0002.** `direction` es nullable. Un ajuste guardado antes de esa migración no cuenta en la conciliación y aparecería como diferencia (sin confirmar que existan datos así).
16. **Fotos posiblemente públicas.** En producción, `MEDIA_URL` es `/static/media/` ([app/app/settings.py:153](../../app/app/settings.py#L153)). Las fotos de activos podrían servirse sin autenticación (sin confirmar en la config de nginx).

## Sin confirmar

- Que `vehicle_list` falle en ejecución con vehículos sin `VehicleDetail` (riesgo 7).
- Que existan movimientos de ajuste con `direction` nulo en datos reales (riesgo 15).
- Que nginx sirva `/static/media/assets/photos/` sin autenticación (riesgo 16).
- Que el agente Windows externo exista o esté desplegado: no hay código del agente en el repositorio.
- Si la ausencia de auditoría para denegaciones a nivel de vista es intencional (diferencia con F0 §1).
