# F0 · Backlog trazable RF / AC / tareas / pruebas

**Fuente:** `DOC-ACT-REQ-001` v1.0  
**Rama:** `feature/asset-inventory`  
**Uso:** cada fila es un bloque de implementación y aceptación. No se cierra un RF sin sus AC y pruebas asociadas.  
**Estado:** Actualizado con decisiones P-01, P-02, P-03, P-04, P-06, P-07, P-13, P-15, P-16 y P-17 (AC de P-17 desde el 2026-12-23).

## 1. Backlog funcional

| RF | AC | Implementación DB | Implementación lógica | Implementación vistas | Pruebas clave | Fase |
|---|---|---|---|---|---|---|
| **RF-01** Registro y catálogo | AC-01.1 a AC-01.6 | `AssetCategory`, `Asset`, `AssetPhoto`, restricciones de serial único | Servicio CRUD de categorías/activos, estados, foto, auditoría | Listado, formulario, ficha, inactivar | Crear/editar/inactivar categoría; serial duplicado; activo nuevo disponible; foto opcional; auditoría de alta/edición | F1–F3 |
| **RF-02** Alta manual | AC-02.1 a AC-02.5 | `Asset` con campos técnicos opcionales | Servicio de alta manual sin agente; validaciones de categoría/bodega/estado/inventario | Formulario manual; mensajes de faltantes/duplicados | Alta sin captura; periférico sin CPU/RAM; queda disponible; mensajes claros | F2–F3 |
| **RF-03** Inventario físico | AC-03.1 a AC-03.6 | `Asset.inventory_number` único condicional; `UniformDetail.uniform_code` único; sin autoincremento, salvo la generación configurable de P-17 | Validación de obligatoriedad por categoría; unicidad global; no reutilización; uniforme con código individual | Campo visible/condicional en ficha/listado/búsqueda/reporte | Manual cuando aplica; duplicado rechazado; no se reutiliza tras baja; uniforme serializado sin `inventory_number` por defecto | F1–F3 |
| **RF-04** Ficha técnica | AC-04.1 a AC-04.7 | `ComputerAssetDetail`, `AssetVersion` | Servicio de ficha técnica, origen manual/agent, actualización, export PDF | Pestaña técnica; origen; última actualización; export | Ficha incompleta permitida; origen visible; actualización; export PDF; costo oculto | F1–F3 |
| **RF-05** Captura automática | AC-05.1 a AC-05.7 | `ComputerAssetDetail.raw_payload`, `disks`, `mac_addresses`, `agent_version`, `CaptureDevice`, auditoría | Endpoint `POST /assets/api/capture/`; token user/device revocable; validación de payload; creación/actualización; fallback manual | Botón "Get System Data"; estado del agente; mensajes | Token válido/revocado; agente disponible/ausente; payload incompleto; serial coincide; revisar/corregir; auditoría con dispositivo | F2–F4 |
| **RF-05 · P-15/P-16** Autoescaneo del equipo asignado | AC-05.8 a AC-05.16 | `CaptureTicket` (hash, usuario, activo, asignación, vencimiento, uso); `capture_source`/`source` = `self_scan`; auditoría `issue_scan_ticket`/`self_capture` | Emisión de ticket con límite; endpoint `POST /assets/api/self-scan/`; revalidación de asignación y serial; actualización sin borrar campos; denegaciones auditadas fuera de la transacción; ajuste `ASSETS_SELF_SCAN_ENABLED` encendido por defecto; endpoint de estado; mensajes `serial_mismatch`/`serial_generic`/`serial_missing` (P-16) | Botón "Scan this computer" en My Assets (escritorio); descarga del `.cmd`; espera automática con consulta de estado cada 3 s; resultado sin recargar; última captura visible | Ticket vigente/vencido/usado; equipo no asignado o asignación cerrada; serial distinto o genérico; `asset_id` distinto; payload con inventario/costo; campos vacíos no borran; límite de tickets; usuario sin `Employee`; mensaje de serial no coincidente con ambos seriales; estado solo visible para el dueño del ticket | F2–F4 |
| **RF-05 · P-17** Alta y traslado por escaneo | AC-05.17 a AC-05.30 (§4, "P-17 · Criterios de aceptación") | `ComputerAssetDetail.device_type` y `peripherals`; `AssetAssignment.location` opcional (pendiente de ubicación); `CaptureTicket.purpose` con activo y asignación opcionales; `AssetTransfer`; `InventoryCodeSettings`; migraciones desde la `0009` | Decisión según el serial (alta, asignación, actualización P-15, traslado con confirmación); rechazo de máquina virtual, serial genérico y tope de 3; excepción a RF-08 con aviso; correo a A y a `can_manage_assets`; disputa de 7 días y resolución; generación del código con `select_for_update` | Botón "Scan a computer" con advertencia de propiedad; confirmación del traslado en la espera; "Dispute transfer"; filtro "Scan alerts"; resolución de disputas; configuración del código (superadmin); asignar código y ubicación pendiente | Cada caso del serial; máquina virtual; tope de 3; traslado sin confirmar no cambia nada; traslado entre localizaciones; disputa fuera de plazo; reversión; manager fuera de su localización; código duplicado o concurrente; configuración solo superadmin | F2–F4 |
| **RF-06** Upgrades e historial | AC-06.1 a AC-06.5 | `AssetVersion` con snapshot y `changed_fields` | Servicio de nueva versión sin sobrescribir; diff; historial | Pestaña historial; versión vigente/anterior | Nueva versión; campos modificados; historial tras cambio de empleado/bodega; inventario intacto | F1–F3 |
| **RF-07** Bodega central | AC-07.1 a AC-07.5 | `Warehouse`, `WarehouseMovement` | CRUD de bodegas; entrada/salida/transferencia; filtros; validación disponibilidad | Listado de bodegas; disponibles; filtros | Bodega central; activo no disponible no asignable; movimientos con motivo; filtros; sin FK a Locations | F1–F3 |
| **RF-08** Descontinuados | AC-08.1 a AC-08.5 | `Warehouse` tipo `discontinued` y `parent` para subbodega; estados `discontinued`/`retired` | Servicio de descontinuación/baja; bloqueo de asignación; export | Listado de descontinuados; formulario de motivo/destino | Mover a descontinuados; no asignable; distinción descontinuado/baja; export; sin jerarquía de Locations | F1–F3 |
| **RF-09** Asignación | AC-09.1 a AC-09.5 | `AssetAssignment`; constraint de asignación activa; `location` exacta | Servicio transaccional; empleado activo; localización default/adicional; una activa; sin hijos | Formulario de asignación; perfil de empleado | Activo no disponible; empleado inactivo; dos activos; empleado con varios; estado actualizado; localización exacta | F1–F3 |
| **RF-10** Desasignación | AC-10.1 a AC-10.5 | `AssetAssignment.returned_at`, `final_status` | Cerrar asignación; devolver o reasignar en una transacción; pendientes con `is_active` y parseo de `termination_date` | Acciones desde activo/empleado; pendientes de devolución | Cerrar con motivo; devolver; reasignar; inactivos con pendientes; fecha inválida controlada; historial completo | F2–F3 |
| **RF-11** Mis activos | AC-11.1 a AC-11.5 | Selector de asignaciones por empleado autenticado | Filtro por empleado; sin costo; solo lectura, salvo el autoescaneo de P-15 | Vista "My Assets" responsive | Solo propios; ficha/historial; sin costo/proveedor; sin edición; móvil | F2–F3 |
| **RF-12** Roles y costo | AC-12.1 a AC-12.6 | `Employee.is_asset_cost_manager`; campos de costo en `Asset`; sin data migration | Helpers de permiso; exclusión de costo en querysets/reportes/exports; auditoría de denegación | Asignación del flag en administración de roles; pestaña costo condicional; mensaje denegado | Matriz de roles; costo oculto en HTML/PDF/Excel; rechazo server-side; log de intento; no auto-concesión | F1–F4 |
| **RF-13** Auditoría y reportes | AC-13.1 a AC-13.5 | `AssetAuditLog`; índices de reportes | Servicio de auditoría; reportes por localización/estado/categoría/empleado; PDF/Excel | Menú Reportes; filtros; export | Auditoría de todas las operaciones; valores anteriores/nuevos; filtros; export; costo según perfil | F2–F4 |
| **RF-14** Uniformes | AC-14.1 a AC-14.6 | `Asset` + `UniformDetail` serializado; `uniform_code` único; sin stock por cantidad | Servicio de creación, asignación, devolución, reposición, pendientes; auditoría `replacement` | Unidades; asignaciones; devoluciones; pendientes; historial | Crear unidad serializada; asignar a empleado activo; devolver; reponer; pendientes; historial; no stock | F1–F3 |
| **RF-15** Vehículos | AC-15.1 a AC-15.7 | `VehicleDetail` con placa/VIN únicos; documentos/vencimientos | Servicio de asignación con kilometraje; alertas; estados; historial | Ficha vehículo; documentos; vencimientos; reportes | Placa/VIN duplicados; asignación con km; alertas; estados; historial; reporte | F1–F3 |
| **RF-16** Consumibles | AC-16.1 a AC-16.6 | `Provider`, `ConsumableMaterial`, `ConsumableLot`, `ConsumableMovement`; proveedor por lote | Recepción/consumo/devolución/ajuste; saldo transaccional; stock mínimo; reportes; múltiples proveedores por material | Proveedores; materiales; lotes/stock; movimientos; conciliación | Propio/tercero; recepción; consumo descuenta; devolución; stock mínimo; mismo material con dos proveedores; reportes sin depreciación | F1–F4 |

## 2. Backlog no funcional

| RNF | Criterio | Tareas | Pruebas |
|---|---|---|---|
| **RNF-01** Seguridad | Sesión autenticada y permisos server-side; costo protegido en reportes/exportaciones; token de agente revocable | Decoradores, selectores seguros, auditoría de denegación, validación de `CaptureDevice` | Acceso sin sesión; roles; intento de costo; export sin costo; token revocado |
| **RNF-02** Integridad | Sin asignaciones activas duplicadas, inventario/serial duplicado ni activos sin bodega/estado; sin stock negativo | Constraints, transacciones, validaciones de servicio | Duplicados; concurrencia; stock negativo; activo sin bodega; dos asignaciones activas |
| **RNF-03** Usabilidad | Validaciones claras, errores comprensibles, navegación consistente | Formularios, mensajes, estados vacíos, sidebar | Revisión UX; pruebas de formularios |
| **RNF-04** Compatibilidad | Chrome, Edge, Firefox; captura en Windows 10/11 con agente | Pruebas cross-browser; fallback manual; contrato de agente | Matriz de navegadores; agente/no agente; token inválido |
| **RNF-05** Rendimiento | Listados y búsquedas paginados e indexados | Índices, paginación, `select_related` | Listados con volumen; tiempos de respuesta |
| **RNF-06** Mantenibilidad | App Django independiente, migraciones y respaldo PostgreSQL | App `assets`, migraciones, documentación, staging | Migración limpia; restore de backup; smoke test |

## 3. Primer bloque de implementación · DB-01 a DB-07

Este bloque es el primer entregable después de F0. No incluye aún vistas de negocio ni flujos completos.

| ID | Entregable | Criterio de aceptación |
|---|---|---|
| **DB-01** | Crear app `assets`, registrarla en `settings.py`, incluir `assets.urls` y estructura base de migrations/models | `manage.py check` sin errores; app reconocida por Django; sin lógica de negocio todavía |
| **DB-02** | Agregar `Employee.is_asset_cost_manager`; crear `AssetCategory` y `Warehouse` con `parent` para subbodegas, sin FK a `Locations` | Migración de esquema sin data migration; una sola bodega central activa; constraint probado |
| **DB-03** | Crear `Asset`, `AssetPhoto`, `ComputerAssetDetail`, `VehicleDetail` y `UniformDetail` | Modelos migran; serial/inventory/placa/VIN/uniform_code únicos cuando aplica; uniforme serializado sin stock |
| **DB-04** | Crear `AssetAssignment`, `WarehouseMovement` y `AssetVersion` | Una sola asignación activa por activo; movimientos con motivo; versiones consecutivas por activo |
| **DB-05** | Crear `AssetAuditLog` | Índices por entidad/fecha; acciones de captura, costo, reemplazo y denegación soportadas |
| **DB-06** | Crear `Provider`, `ConsumableMaterial`, `ConsumableLot` y `ConsumableMovement` | Proveedor por lote; mismo material con varios proveedores; saldo no negativo validado en servicio posterior |
| **DB-07** | Crear `CaptureDevice`, completar constraints/índices, seeds iniciales y verificar migraciones | Token hasheado/revocable; `makemigrations --check` limpio; `migrate` local exitoso; sin cambios en `Locations` ni `termination_date` |

**Condición de cierre del bloque DB:**

- No se modificó `Locations` para agregar `parent`.
- No se agregó campo fecha para `termination_date`.
- No se ejecutó data migration de costo.
- Las migraciones aplican en base local limpia y en staging.
- No se crearon vistas, templates ni URLs de negocio fuera del scaffolding mínimo.
- Se consulta al usuario antes de avanzar al siguiente bloque.

## 4. Orden de implementación recomendado

### Ola 1 · Núcleo de activos y asignaciones

1. F1: categorías, bodegas, activos, fotos, asignaciones, movimientos, auditoría.
2. F2: CRUD, asignación/desasignación, descontinuación, permisos y costo.
3. F3: listado, ficha, formularios, "Mis activos" y reportes base.
4. Cierre: RF-01, RF-02, RF-03, RF-07, RF-08, RF-09, RF-10, RF-11, RF-12, RF-13.

### Ola 2 · Ficha técnica y agente

1. F1: `ComputerAssetDetail`, `AssetVersion`, `CaptureDevice`.
2. F2: captura, versionado, endpoint autenticado con token user/device.
3. F3: pestaña técnica, botón, historial, export PDF.
4. Cierre: RF-04, RF-05, RF-06.

### Ola 3 · Uniformes y vehículos

1. F1: `UniformDetail` serializado y `VehicleDetail`.
2. F2: asignación/devolución/reposición de uniformes; documentos y kilometraje de vehículos.
3. F3: vistas especializadas.
4. Cierre: RF-14, RF-15.

### Ola 4 · Consumibles y cierre

1. F1: `Provider`, materiales, lotes, movimientos.
2. F2: recepción, consumo, devolución, saldo y múltiples proveedores.
3. F3/F4: stock, conciliación, reportes y alertas.
4. Cierre: RF-16, RNF-05, RNF-06 y regresión completa.

### P-17 · Plan por bloques

Cada bloque lleva sus pruebas y su commit, y se espera el visto bueno antes de pasar al siguiente. Reglas: `03-permisos-reglas-flujos.md` RF-05 · P-17 y flujo 3.12.

| Bloque | Contenido |
|---|---|
| **P17-1 · Modelo** | `ComputerAssetDetail.device_type` (chasis) y `peripherals` (JSON); `AssetAssignment.location` opcional, vacía significa "pendiente de ubicación"; `CaptureTicket.purpose` (`self_scan`/`register`) con activo y asignación opcionales; modelos `AssetTransfer` (de, a, fecha, disputa, resolución) e `InventoryCodeSettings` (habilitado, prefijo, largo, siguiente número). Migraciones desde la `0009`. |
| **P17-2 · Servicio de escaneo** | Decisión según el serial; rechazos por máquina virtual, serial genérico y tope de 3; alta con "Pending review", asignación y ubicación pendiente; equipos retirados, descontinuados o en mantenimiento; traslado con confirmación: el resultado queda esperando confirmación hasta que vence el ticket y sin confirmar no cambia nada; auditoría de todo. |
| **P17-3 · Endpoint y script** | Captura con ticket `register`; el script detecta máquinas virtuales, lee chasis, monitores y periféricos, y muestra la advertencia de propiedad. Versión `register-scan-1.0`. Incluye la vista POST que emite el ticket y descarga el script, sin botón. |
| **P17-4 · My Assets** | Botón "Scan a computer" con la advertencia; espera con confirmación del traslado; "Dispute transfer" durante 7 días. Incluye el servicio `dispute_transfer`; el correo y la resolución quedan en P17-5. |
| **P17-5 · Avisos y disputas** | Correo a A (Brevo) y a `can_manage_assets`; filtro "Scan alerts" en el listado; pantalla para resolver la disputa (confirmar o revertir). Hecho (2026-12-23): incluye `Asset.scan_alert` con "Mark reviewed" (migración `0011`) y correo de la resolución a A y a quien escaneó. |
| **P17-6 · Código y ubicación** | Pantalla de configuración del código (solo superadmin); asignar código generado o digitado (admin, todos; manager, su localización), que quita "Pending review"; completar la ubicación pendiente (solo admin). |
| **P17-7 · Documentación y UAT** | `docs/contexto/assets.md`, F0 `02`, `04` (AC) y `05`, checklist UAT y guías `.md`. Hecho (2026-12-23): AC-05.17 a AC-05.30, casos UAT-69 a UAT-84 y guías por rol en español e inglés. Las guías `.docx` quedan pendientes. |

Decisiones del plan:

- El traslado espera confirmación solo hasta que vence el ticket (30 minutos), para no tener un estado pendiente que dure días.
- P17-6 va al final porque no bloquea el alta: hasta entonces los equipos quedan en "Pending review".

### P-17 · Criterios de aceptación

| AC | Criterio | Pruebas automáticas | UAT |
|---|---|---|---|
| **AC-05.17** | Todo usuario con `Employee` activo ve "Scan a computer" en My Assets (escritorio); la descarga exige aceptar la advertencia de propiedad y emite un ticket `register` de un solo uso, 30 minutos, con el límite por hora y la regla de un pendiente de P-15. | `tests_register_scan.py` (ticket y vista de descarga) | UAT-69 |
| **AC-05.18** | Una máquina virtual, un serial genérico o vacío, o un usuario con 3 computadores o tablets asignados se rechazan con mensaje claro y auditoría `denied`; el ticket queda consumido. | `tests_register_scan.py` (rechazos) | UAT-70, UAT-71 |
| **AC-05.19** | Un serial no registrado crea el activo en `COMPUTER`, bodega central, "Pending review", con ficha, software, tipo de equipo, periféricos, marca y modelo, y lo asigna a quien escanea en la misma transacción. | `tests_register_scan.py`, `tests_brand_model.py` | UAT-72 |
| **AC-05.20** | Un equipo registrado sin asignar se asigna directo; uno ya asignado al mismo usuario solo actualiza la ficha con las reglas de P-15. | `tests_register_scan.py` | UAT-73 |
| **AC-05.21** | Un equipo asignado a otra persona muestra su nombre y pide confirmar; sin "Confirm transfer" no cambia nada, "Decline" o el vencimiento descartan la captura, y al confirmar el traslado es inmediato, también entre localizaciones. | `tests_register_scan.py` (traslado y confirmación) | UAT-74, UAT-75 |
| **AC-05.22** | Quien tenía el equipo recibe un correo del traslado y puede disputarlo con motivo durante 7 días desde "Transferred from you"; fuera de plazo se rechaza. | `tests_register_scan.py` (disputa y correos) | UAT-76 |
| **AC-05.23** | Un admin resuelve la disputa: "Confirm transfer" deja el equipo con quien escaneó y "Revert transfer" lo devuelve a la persona anterior en su localización; se rechaza si el equipo cambió de manos o esa persona ya no está activa; ambas personas reciben el resultado por correo. | `tests_register_scan.py` (resolución) | UAT-77 |
| **AC-05.24** | Un equipo retirado, descontinuado, en mantenimiento o inactivo se asigna igual, queda en "Scan alerts" con correo a los admins y sale del filtro con "Mark reviewed". | `tests_register_scan.py` (avisos) | UAT-78 |
| **AC-05.25** | Sin `Employee.Location` activa, la asignación queda "Pending location"; solo los admins la ven en el filtro y el dashboard, y la completan desde la ficha. | `tests_register_scan.py`, `tests_inventory_code.py` | UAT-79 |
| **AC-05.26** | Solo un superadmin configura el código de inventario (habilitado, prefijo, largo y siguiente número). | `tests_inventory_code.py` (configuración) | UAT-80 |
| **AC-05.27** | Con la generación encendida, "Generate inventory number" asigna el siguiente código libre, saltando los que ya existen; apagada, el código se digita y debe ser único. Asignarlo quita "Pending review". | `tests_inventory_code.py` (asignación y salto de códigos en uso; la concurrencia la cubre `select_for_update`, sin prueba automática) | UAT-81 |
| **AC-05.28** | Un manager asigna el código solo a equipos asignados en su localización exacta; fuera de ella o con ubicación pendiente se rechaza y se audita `denied`. | `tests_inventory_code.py` (permisos) | UAT-82 |
| **AC-05.29** | La ficha técnica y el PDF muestran tipo de equipo y periféricos; los periféricos no se crean como activos. | `tests_brand_model.py` | UAT-83 |
| **AC-05.30** | Emisión, alta, asignación, traslado, disputa, resolución, aviso, código y ubicación quedan en la auditoría con usuario, activo, IP y fecha. | `tests_register_scan.py`, `tests_inventory_code.py` (acción, usuario y before/after; la IP se revisa en UAT) | UAT-84 |

## 5. Definición de terminado por RF

Un RF se considera terminado cuando:

- [ ] Tiene modelo, migración y restricciones aplicadas.
- [ ] Tiene servicio con validaciones y transacciones.
- [ ] Tiene formulario/vista con permisos correctos.
- [ ] Tiene pruebas unitarias e integración de sus AC.
- [ ] Está mapeado en la matriz RF/AC/prueba.
- [ ] Está probado con los roles de la matriz de permisos.
- [ ] No expone costo a perfiles no autorizados.
- [ ] Genera auditoría de las operaciones relevantes.
- [ ] Implementa las decisiones P-01, P-02, P-03, P-04, P-06 y P-13.
- [ ] Fue demostrado y aprobado en revisión interna.
- [ ] No rompe módulos existentes (`workOrder`, `mobile`, `authentication`).

## 6. Trazabilidad resumida

| Bloque | RF | Hito |
|---|---|---|
| Catálogo y activos | RF-01, RF-02, RF-03 | H1/H2 |
| Ficha técnica y agente | RF-04, RF-05, RF-06 | H2/H4 |
| Bodegas y descontinuados | RF-07, RF-08 | H2 |
| Asignaciones y usuario final | RF-09, RF-10, RF-11 | H2/H3 |
| Permisos, costo y auditoría | RF-12, RF-13 | H2/H4 |
| Uniformes y vehículos | RF-14, RF-15 | H3 |
| Consumibles y proveedores | RF-16 | H3/H4 |
| No funcionales | RNF-01 a RNF-06 | H1–H5 |

## 7. Matriz de aceptación del cliente

La matriz del documento fuente se usará en UAT con los resultados:

- `Cumple`
- `No cumple`
- `Parcial`

Cada fila de la matriz debe enlazar a:

- RF y AC.
- Evidencia de prueba.
- Observaciones del cliente.
- Plan de cierre si es `Parcial`.
- Responsable y fecha compromiso.

La aceptación final requiere todos los RF de prioridad Alta en `Cumple` o con plan de cierre aprobado, sin defectos críticos abiertos.
