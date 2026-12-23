# Wiring Connection Admin: avance

Bitácora para continuar entre sesiones. Las entradas archivadas estarán en `docs/avance-archivo-NN.md`.

## Estado actual

- Rama `feature/asset-inventory`; 19 commits (P-17, P-18 y la revisión visual) todavía no están en el remoto. El autoescaneo del equipo asignado (P-15/P-16) está implementado; falta su UAT.
- En curso: P-17, el alta y traslado de equipos por escaneo y el código de inventario posterior. La decisión está documentada en F0 `01`, `03`, `04` y `06`; P-07 quedó cerrada. El plan tiene 7 bloques (P17-1 a P17-7) en F0 `04` §4. P17-1 (modelo y migración `0009`), P17-2 (servicio de escaneo y migración `0010`), P17-3 (endpoint, vista de descarga y script `register-scan-1.0`) y P17-4 (My Assets: "Scan a computer", confirmación del traslado y "Dispute transfer"), P17-5 (correos, filtro "Scan alerts" y resolución de disputas, migración `0011`), P17-6 (configuración y asignación del código de inventario y ubicación pendiente, sin migración) y P17-7 (documentación y UAT) están hechos. P-17 queda completa en código y documentación; falta la prueba en Windows y en el navegador.
- Inventario de software (P-18): los 7 pasos están hechos (modelo, servidor, scripts, permiso de lectura, pestaña "Software", documentación y casos UAT). Falta la prueba manual en Windows y regenerar las guías `.docx`.
- Base local: se borró el equipo DEMO-PC (activo 20, serial B5DFP93) con todo su historial, para probar más adelante el alta por escaneo de P-17.
- La migración `0011` no se ha aplicado a la base local; se aplica con el próximo `docker compose up`.
- La captura envía marca y modelo (solo llenan campos vacíos) y la ficha y su PDF muestran tipo de equipo y periféricos (entrada del 2026-12-23).
- Los 5 modales de My Assets tienen el formato estándar del sistema y se revisó la consistencia visual de los 33 templates de `assets` (entradas del 2026-12-23).
- Siguiente: prueba manual en Windows de P-15, P-17 y P-18 con el checklist (UAT-45 a UAT-85), y después regenerar las guías `.docx`.

## Pendientes

- **Claude, guías `.docx` (P-17 y P-18):** regenerar los 8 `.docx` de `docs/guias/assets/` y tomar capturas de la pestaña "Software" y de las pantallas de P-17 (tarjeta "Scan a computer", confirmación, "Transferred from you", resolución de disputas, "Inventory Codes"). Hace falta instalar la skill `guia-usuario` del zip; los `.md` ya están al día.
- **Prueba manual en Windows y en el navegador (P-15, P-17 y P-18):** una sola sesión con UAT-45 a UAT-85 de `docs/assets-inventory/F5/uat-checklist.csv`, incluidos "Cancel scan", el software (UAT-63 a UAT-68) y el escaneo de P-17 de punta a punta desde el botón de My Assets (no a mano), con la confirmación del traslado y la disputa con dos usuarios. Usar archivos `.cmd` descargados de nuevo (`self-scan-1.2`, `register-scan-1.1`, `it-capture-1.2`). La pantalla de P17-4 no se ha visto en un navegador: las pruebas no ejecutan el JavaScript (solo se revisó su sintaxis). Falta probar el envío al servidor y la detección de máquina virtual en una VM real; la lectura en seco ya se probó en su laptop. De P17-5 falta ver en el navegador el filtro "Scan alerts", "Mark reviewed" y la pantalla de resolución, y comprobar que los correos llegan por Brevo (las pruebas lo simulan). De P17-6 falta ver en el navegador la pantalla "Inventory Codes", el botón o campo del código en la ficha y el selector de ubicación pendiente. De la revisión visual del 2026-12-23 falta ver los botones "Close" de consumibles, los badges "Closed" y "Pending location" y el pie de los modales de My Assets.
- **Por decidir:** qué hacer con `claude-code-skills-diseno-manual.zip` (contiene las skills `guia-usuario` y `revisar-diseno`; no va a git).
- **Por revisar:** `docker-compose-deploy copy.yml` está en git y parece una copia suelta.
- **Cliente, no bloqueantes:** P-05, P-08 a P-12 y P-14 en `docs/assets-inventory/F0/06-pendientes-y-aprobacion.md`.

# Entradas

La más reciente va arriba.

## 2026-12-23 · Revisión de consistencia visual del módulo `assets`

- **Qué se hizo:** se leyeron los 33 templates de `app/templates/assets/` y se compararon con el patrón del módulo (`base_assets.html`, botón rojo "Close" al final de la barra de acciones y botón principal antes que el rojo) y con el sistema antiguo (modales con `modal-header`, `modal-body` y `modal-footer`).
  - Consumibles: "Consumables" y "Stock" (azules) pasan a "Close" en rojo hacia el listado de lotes, en Providers, Materials, Reconciliation y Movement report; el listado de lotes ganó "Close" hacia el dashboard.
  - Providers y Materials dicen "Deactivate/Activate", como Categories y Warehouses (antes "Disable/Enable").
  - Reports: "Filter" va antes de "Clear", como en Cost Permissions y Software.
  - Títulos en mayúscula inicial como los demás: "Inventory Code Settings" y "Resolve Transfer Dispute".
  - Estado "Closed" como badge gris en Assignments y My Assets; la ubicación vacía (P-17) muestra "Pending location" en Assignments, My Assets y el dashboard.
  - Capture Devices: el formulario usa `_form_fields.html` (ayuda y errores iguales a los otros), la columna "Created" tiene el formato de fecha de la tabla y se corrigió el texto de confirmación de "Revoke".
  - Assets: el `colspan` de la lista vacía depende de si se ve el costo.
  - My Assets (sobre el commit `737208e`): en el pie de los modales el botón principal va antes que "Cancel" o "Stay here", como en los formularios del módulo y en los modales del sistema antiguo (`delete_daily.html`).
  - Pruebas: `assets` completo, 473 OK.
- **Archivos:** 13 templates de `app/templates/assets/`; `docs/especificacion.md`; este archivo.
- **Decisiones (Paulo):** los campos obligatorios se dejan sin marcar (ningún formulario del módulo los marca: los 13 templates que usan `_form_fields.html` y la ficha técnica).
- **Sin cambiar:** las listas con filtros de Assets, Vehicles, Uniforms y Consumables no tienen "Clear", y los errores no usan `is-invalid` ni `aria-describedby`. No se abrió ninguna pantalla en el navegador.
- **Siguiente:** ver las pantallas cambiadas en el navegador junto con la prueba manual pendiente.

## 2026-12-23 · My Assets: modales con el formato estándar

- **Qué se hizo:** "Scan a computer", el resultado del registro, "Scan completed", "Scan rejected" y "Dispute transfer" pasan del estilo propio (sin encabezado, 400 px, ícono de color) al modal estándar de Bootstrap, como "Get System Data": encabezado con título y X, cuerpo y pie con "Cancel"/"Close" en `btn-danger` y la acción en `btn-primary`. La casilla de propiedad ahora es un `form-check` con etiqueta enlazada, dentro de un recuadro gris; antes se salía del margen. Se quitaron el CSS y los íconos SVG que ya no se usan. En "Scan completed", cerrar con la X o con "Stay here" detiene la cuenta regresiva (evento `hide.bs.modal`).
- **Verificación:** capturas en el navegador de "Scan a computer", del resultado del registro y de "Dispute transfer". "Scan completed" y "Scan rejected" no se vieron, porque el usuario local no tiene un equipo asignado que se pueda escanear. Pruebas: proyecto completo, 557 OK.
- **Archivos:** `app/templates/assets/my_assets.html`; `docs/contexto/assets.md`; F0 `03`; `docs/especificacion.md`; este archivo.
- **Decisiones:** Paulo eligió el formato estándar del sistema para los 5 modales de la página, no solo para "Scan a computer".
- **Siguiente:** prueba manual en Windows y en el navegador (UAT-45 a UAT-85), donde se ven también "Scan completed" y "Scan rejected".

## 2026-12-23 · P-17, bloque P17-7 (documentación y UAT)

- **Qué se hizo:**
  - `docs/contexto/assets.md`: rutas, modelos, roles y riesgos de P-17, sección nueva "Alta y traslado por escaneo (P-17)", filas de `notifications.py` y de los scripts, y conteo de pruebas (473 en `assets`). Se corrigieron las referencias de línea de todo el archivo (unos 300 enlaces): las de función por nombre y las numéricas siguiendo con `git blame` la línea que señalaban; unas 15 que ya estaban mal desde antes se ubicaron a mano.
  - F0 `04`: AC-05.17 a AC-05.30 con sus pruebas y casos UAT; P17-7 marcado como hecho.
  - F0 `05`: datos de prueba de P-17, fila RF-05 · P-17 en la matriz, SEC-28 a SEC-33, INT-14 a INT-17 y el paso 8.1 del guion.
  - F5: UAT-69 a UAT-84 en `uat-checklist.csv` y P-17 en `manual-usuario-por-rol.md`.
  - Guías `.md` en español e inglés: empleado (tareas 5 "Escanear un computador que no está en mi lista" y 6 "Disputar un traslado"), administrador (tareas 22 a 26: avisos, disputas, ubicación pendiente, código y su configuración), manager (tarea 18, código en su localización) y supervisor (paso 5 de la tarea 10). Se corrigió el texto de "Pending review", que ya no dice "Created by the capture agent".
  - F0 `02` ya estaba al día desde los bloques anteriores; no se tocó.
  - Pruebas: proyecto completo, 557 OK. No hubo cambios de código.
- **Archivos:** `docs/contexto/assets.md`; F0 `04` y `05`; `docs/assets-inventory/F5/uat-checklist.csv` y `manual-usuario-por-rol.md`; las 8 guías `.md` de `docs/guias/assets/`; este archivo.
- **Decisiones (Claude):** las tareas nuevas del administrador van al final (22 a 26) para no renumerar las que ya citan otras guías; las guías nuevas no llevan capturas hasta regenerar los `.docx`. En los AC se dejó escrito que la concurrencia del código y la IP de la auditoría no tienen prueba automática.
- **Siguiente:** prueba manual en Windows y en el navegador (UAT-45 a UAT-84).

## 2026-12-23 · P-17, marca, modelo, tipo de equipo y periféricos en la ficha

- **Paso:** ajuste dentro de P-17, antes de P17-7.
- **Qué se hizo:**
  - Captura: `Read-Computer` (compartido por los 3 scripts) envía `brand` (`Win32_ComputerSystem.Manufacturer`) y `model` (`Model`, o `Win32_ComputerSystemProduct.Version` en Lenovo). La consola muestra "Brand / model". Versiones `it-capture-1.2`, `self-scan-1.2` y `register-scan-1.1`.
  - Servidor: `brand` y `model` aceptados en los tres endpoints; se descartan los valores genéricos (`GENERIC_BRAND_MODEL`); `_fill_brand_model` solo llena los campos vacíos del activo y lo deja en la auditoría, en `AssetVersion.changed_fields['asset']` y en `updated_fields`. El alta por escaneo crea el equipo con marca y modelo.
  - Ficha técnica: fila "Device type" y tabla "Peripherals" (tipo, nombre, fabricante y serial) o "No peripherals detected"; visible para admins y para el usuario asignado.
  - Pruebas: `assets/tests_brand_model.py` (15 pruebas, escritas antes del cambio y fallando). `assets` completo: 471 pruebas OK.
- **Archivos:** `app/assets/self_scan_script.py`, `capture_script.py`, `register_scan_script.py`, `services.py`, `tests_brand_model.py`, `tests_software.py`, `tests_register_scan.py`; `app/templates/assets/asset_detail.html`; F0 `02`, `docs/contexto/assets.md`, `docs/especificacion.md` y este archivo.
- **Decisiones (Paulo):** la marca y el modelo capturados solo llenan los campos vacíos; nunca pisan lo que corrigió un admin.
- **Checklist:** se agregó UAT-85 (el escaneo no pisa una marca ya registrada y llena el modelo vacío); en "Estado actual" y "Pendientes" se unieron las dos pruebas en Windows y se corrigió cuántos commits faltan en el remoto.
- **PDF técnico:** después del commit `ecf3102`, "Export PDF" también muestra "Device type" en "Technical data" y una sección "Peripherals" (tabla o "No peripherals detected."), en `app/assets/reports.py`, con 2 pruebas más en `tests_brand_model.py` que leen el texto del PDF.
- **Pendiente:** un script `.cmd` descargado antes de este cambio sigue funcionando, pero sin enviar la marca ni el modelo.
- **Siguiente:** bloque P17-7, documentación y UAT.

## 2026-12-23 · P-17, bloque P17-6 (código de inventario y ubicación pendiente)

- **Qué se hizo:**
  - Permisos: `can_configure_inventory_code` (solo `is_superAdmin` sin `is_read_only`) y `can_assign_inventory_code` (admin, o manager con el equipo asignado en su localización exacta).
  - Servicios: `update_inventory_code_settings`, `assign_inventory_code` (generado con salto de códigos en uso, o digitado y único; quita `needs_review`, crea `AssetVersion`, audita `assign_inventory_code`) y `set_assignment_location`. Los rechazos de permiso se auditan como `denied`.
  - Selectores: `pending_location_count`, filtro `pending_location` y anotación `has_pending_location` en el listado.
  - Vistas y URLs: `inventory-code/settings/`, `POST assets/<id>/inventory-code/` y `POST assignments/<id>/location/`.
  - Pantallas: nueva `inventory_code_settings.html` y enlace "Inventory Codes" en Setup (solo superadmin); en la ficha, botón "Generate inventory number" o campo para digitarlo, y selector "Pending location" en "Active assignment"; opción y badge "Pending location" en el listado; aviso con conteo en el dashboard. El texto de "Pending review" ya no dice siempre "Created by the capture agent".
  - Pruebas: `assets/tests_inventory_code.py` (22 pruebas). Proyecto completo: 540 pruebas OK. Sin migración: las acciones de auditoría ya estaban en la `0010`.
- **Archivos:** `app/assets/permissions.py`, `services.py`, `selectors.py`, `forms.py`, `views.py`, `urls.py`, `context_processors.py`, `tests_inventory_code.py`; `app/templates/assets/inventory_code_settings.html`, `asset_detail.html`, `asset_list.html`, `dashboard.html`; `app/templates/partials/sidebar.html`; F0 `02` y `03`, `docs/especificacion.md` y este archivo.
- **Decisiones (propuestas por Claude, aprobadas por Paulo):** la ubicación pendiente admite cualquier localización activa, no solo las del empleado; la configuración es solo de `is_superAdmin` (no basta `is_staff`); un equipo que ya tiene número no se cambia desde la ficha, sino con "Edit Asset"; con la generación encendida se ignora lo digitado.
- **Siguiente:** bloque P17-7, documentación y UAT.

## 2026-12-23 · P-17, bloque P17-5 (avisos y disputas)

- **Qué se hizo:**
  - Modelo: `Asset.scan_alert` (`retired`, `discontinued`, `maintenance`, `inactive`) y choice de auditoría `review_scan_alert`; migración `0011_p17_scan_alert`.
  - `assets/notifications.py` (nuevo): correos por Brevo después del commit. A A al confirmarse el traslado; a los admins por aviso de escaneo y por disputa abierta; a A y a quien escaneó al resolver la disputa. Sin `BREVO_API_KEY` no envía; un fallo solo queda en el log.
  - Servicios: el escaneo guarda `scan_alert`; `clear_scan_alert` ("Mark reviewed"); `resolve_transfer` con `confirm`/`revert`. Los rechazos se auditan como `denied` fuera de la transacción, para que no se pierdan con el rollback.
  - Selectores y vistas: filtro `review=scan_alerts` (solo admins), `scan_alert_count`, `open_dispute_for_asset`, `transfer_for_resolution`; `POST assets/<id>/scan-alert/review/` y `transfers/<id>/resolve/`.
  - Pantallas: opción "Scan alerts" y badges en el listado, aviso con conteo en el dashboard, avisos con "Mark reviewed" y "Resolve dispute" en la ficha, y la pantalla nueva `transfer_resolve.html`.
  - Pruebas: clases nuevas `ScanNotificationTests`, `TransferResolutionServiceTests`, `ScanAlertTests` y `TransferResolveScreenTests` (38 pruebas). Proyecto completo: 518 pruebas OK.
- **Archivos:** `app/assets/models.py`, `migrations/0011_p17_scan_alert.py`, `notifications.py`, `services.py`, `selectors.py`, `views.py`, `urls.py`, `tests_register_scan.py`; `app/templates/assets/asset_list.html`, `asset_detail.html`, `dashboard.html`, `transfer_resolve.html`; F0 `02`, `03` y `04`, `docs/especificacion.md` y este archivo.
- **Decisiones:**
  - Paulo: el aviso de escaneo queda en un campo y lo limpia un admin con "Mark reviewed", en vez de deducirlo de la auditoría.
  - Paulo: al resolver una disputa se avisa por correo a los dos usuarios.
  - Por defecto (Claude): el correo no bloquea la operación; los destinatarios admin son los `is_superAdmin`/`is_admin` activos sin `is_read_only` y los `is_staff`; "Revert" devuelve el equipo a la localización anterior de A sin el tope de 3, y se rechaza si el equipo cambió de manos o A está inactivo; la nota es opcional.
- **Siguiente:** bloque P17-6, código de inventario y ubicación pendiente.

## 2026-12-23 · P-17, bloque P17-4 (My Assets)

- **Qué se hizo:**
  - `services.dispute_transfer`: solo quien tenía el equipo, dentro de 7 días y con el traslado `completed`; motivo obligatorio de hasta 500 caracteres; audita `dispute_transfer`, y los rechazos como `denied`. No cambia la asignación.
  - Los tickets `register` terminados guardan el resultado en `result_code` (`registered`, `assigned`, `updated`, `transferred`). Un traslado vencido al confirmar ya no conserva el mensaje "Assigned to…".
  - Selectores: `scan_ticket_status` entiende el ticket `register` (`awaiting_confirmation` con el nombre de A y cuenta atrás, mensaje por resultado, `outcome`, `asset_name`); `open_register_ticket` y `transfers_from_employee`. `latest_scan_tickets` ahora solo mira tickets `self_scan`.
  - Vistas: `POST my-assets/scan-status/<id>/confirm/` y `POST my-assets/transfers/<id>/dispute/`; cabecera `X-Scan-Confirm-Url` en la descarga.
  - My Assets: tarjeta "Computer not in your list?" con "Scan a computer" y modal de propiedad; espera con "Cancel scan"; panel "Confirm transfer"/"Decline"; modal de resultado que recarga la lista; bloque "Transferred from you" con "Dispute transfer" y modal del motivo.
  - Pruebas: clases nuevas `TransferDisputeServiceTests`, `RegisterScanStatusTests` y `RegisterScanScreenTests` (30 pruebas).
- **Archivos:** `app/assets/services.py`, `selectors.py`, `views.py`, `urls.py`, `tests_register_scan.py`, `app/templates/assets/my_assets.html`, F0 `02` (§7.4.1) y `04`, `docs/especificacion.md` y este archivo. Proyecto completo: 480 pruebas OK.
- **Decisiones por defecto (Claude, aceptadas por Paulo):**
  - Tras un escaneo exitoso se recarga My Assets; no se abre la ficha, porque el equipo puede estar en "Pending review".
  - "Decline" usa la cancelación existente (`transfer_declined`).
  - El botón solo aparece con `ASSETS_SELF_SCAN_ENABLED` y `Employee` activo. La disputa no depende de ese flag.
  - A otra persona que intente disputar se le responde 404.
- **Forma de trabajo:** Paulo pidió implementar el bloque completo por fases, sin aprobar archivo por archivo.
- **Siguiente:** bloque P17-5, avisos y disputas.

## 2026-12-23 · P-17, bloque P17-3 (endpoint y script de escaneo)

- **Qué se hizo:**
  - `register_scan_script.py`: script `register-scan-1.0` que reusa `Read-Computer` de P-15, quita `asset_id` y agrega `is_virtual_machine`, `device_type` (chasis) y `peripherals`. Repite la advertencia de propiedad y muestra un mensaje por resultado.
  - `POST /assets/my-assets/register-scan/` (`my_asset_register_scan`): exige `ownership_confirmed`, emite el ticket `register` y descarga `register-scan.cmd`.
  - `POST /assets/api/register-scan/` (`api_register_scan`): sin CSRF, con ticket Bearer; responde `status`, `asset_id`, `current_holder`, `alert`, `updated_fields` y `missing_fields`.
  - Refactor: `my_asset_scan` comparte `_scan_ticket_error` y `_scan_script_response` con la vista nueva.
  - Pruebas: los datos de `RegisterScanServiceTests` pasaron a `RegisterScanFixtures`; clase nueva `RegisterScanViewTests` (19 pruebas).
  - Lectura en seco en el laptop de Paulo: chasis `laptop`, sin VM, monitor DELL P2217H sin la pantalla interna, teclado y mouse USB/Bluetooth.
- **Archivos:** `app/assets/register_scan_script.py`, `app/assets/views.py`, `app/assets/urls.py`, `app/assets/tests_register_scan.py`, F0 `02` (§7.4.1) y `04`, `docs/especificacion.md` y este archivo. Proyecto completo: 450 pruebas OK.
- **Decisiones de Paulo:** la vista que emite el ticket y descarga el script se adelantó a P17-3, sin botón; P17-4 queda con la pantalla. La prueba de punta a punta la hará desde el botón.
- **Decisiones por defecto (Claude, aceptadas):**
  - El script no rechaza la máquina virtual: la envía para que el servidor la rechace y quede `denied`.
  - No detecta docks ni audífonos. Un monitor virtual que se reporta como HDMI (p. ej. "VDD by MTT") queda como dato del equipo.
  - Si falla la lectura de periféricos o chasis, el escaneo sigue.
- **Siguiente:** bloque P17-4, My Assets.

## 2026-12-23 · P-17, bloque P17-2 (servicio de escaneo)

- **Qué se hizo:**
  - Migración `0010_p17_audit_actions`: acciones de auditoría `transfer`, `scan_alert`, `dispute_transfer`, `resolve_transfer` y `assign_inventory_code`. Solo cambia `choices`; se dejaron listas las de P17-5 y P17-6 para no hacer más migraciones.
  - `services.py`: `issue_register_ticket` (exige la advertencia de propiedad), `register_scan_capture` (rechazos y decisión según el serial) y `confirm_scan_transfer` (traslado con `AssetTransfer`). `cancel_scan_ticket` también rechaza un traslado en espera (`transfer_declined`).
  - Contrato del payload de alta: los campos de P-06 sin `asset_id`, más `is_virtual_machine` (booleano), `device_type` (chasis; un valor desconocido queda en `other`) y `peripherals` (lista de `{kind, name, manufacturer, serial_number}`, máximo 50). P17-3 debe respetarlo.
  - Refactor: `self_scan_capture` y P-17 comparten `_apply_scan_detail`; `_consume_scan_ticket` filtra por `purpose`, así un ticket `register` en el endpoint de P-15 responde `invalid_ticket`; el snapshot de la ficha incluye chasis y periféricos.
- **Archivos:** `app/assets/models.py`, `app/assets/migrations/0010_p17_audit_actions.py`, `app/assets/services.py`, `app/assets/tests_register_scan.py` (37 pruebas nuevas), F0 `02`, `03`, `06` y este archivo. Proyecto completo: 431 pruebas OK.
- **Decisiones de Paulo:** un activo inactivo (`is_active=False`) se trata como retirado: se reactiva, se asigna y queda `scan_alert`.
- **Decisiones por defecto (Claude, aceptadas):**
  - Un borrador del agente con "Pending review" y sin asignar también se asigna por escaneo y conserva la marca.
  - Si `Employee.Location` está inactiva, la asignación queda "pendiente de ubicación".
  - El tope de 3 no aplica si el equipo ya es de quien escanea; se revalida al confirmar el traslado.
  - Origen de la ficha y de la versión: `self_scan`. El serial de un activo que no es computador ni tablet se rechaza (`not_a_computer`); dos altas simultáneas del mismo serial dan `scan_conflict`.
  - La solicitud de traslado se audita como `update` sobre el activo; el traslado confirmado, como `transfer` sobre `AssetTransfer`.
- **Siguiente:** bloque P17-3, el endpoint con ticket `register` y el script (`register-scan-1.0`). El correo a A y a los admins queda en P17-5.

## 2026-12-23 · P-17, bloque P17-1 (modelo y migración 0009)

- **Qué se hizo:**
  - `ComputerAssetDetail`: `device_type` (chasis) y `peripherals` (JSON).
  - `AssetAssignment.location` pasó a ser opcional; vacía significa "pendiente de ubicación".
  - `CaptureTicket`: `purpose` (`self_scan`/`register`), `asset` y `assignment` opcionales con una `CheckConstraint` que los exige en `self_scan`, `pending_payload`, resultado `awaiting_confirmation` y `is_awaiting_confirmation()`. `result` pasó de 20 a 30 caracteres.
  - Modelos nuevos `AssetTransfer` (con `dispute_deadline()` y `can_be_disputed()`) e `InventoryCodeSettings` (`load()` de un solo registro y `format_code()`).
  - Tipos de auditoría `transfer` e `inventory_code_settings`. Las acciones nuevas se agregan en P17-2.
  - Migración `0009_p17_register_scan_models`, aplicada en local.
  - `services.py`: los dos `select_for_update()` sobre asignaciones (devolución y reasignación) pasan a `of=('self',)`, porque PostgreSQL no bloquea el lado opcional de un LEFT JOIN y fallaban 10 pruebas.
- **Archivos:** `app/assets/models.py`, `app/assets/services.py`, `app/assets/migrations/0009_p17_register_scan_models.py`, `app/assets/tests_register_scan.py` (10 pruebas), F0 `02` y este archivo. Proyecto completo: 394 pruebas OK.
- **Decisiones de Paulo:** mientras el traslado espera confirmación, el ticket guarda la captura en `pending_payload` y el equipo encontrado en `asset`, con resultado `awaiting_confirmation`; al confirmar se aplica y, si vence, se descarta.
- **Decisiones por defecto (Claude, aceptadas):** las pruebas de P-17 van en `tests_register_scan.py`, siguiendo el patrón de `tests_self_scan.py` y `tests_software.py`.
- **Siguiente:** bloque P17-2, el servicio de escaneo.

## 2026-12-22 · Documentación de P-17 y plan por bloques

- **Qué se hizo:** se documentó P-17 como decisión cerrada en F0. No se tocó código.
  - F0 `06`: fila P-17, P-07 cerrada, HTTPS confirmado como no disponible y fila en el acta.
  - F0 `01`: alcance y límites, D-05 modificada, D-19 (alta y traslado por escaneo), D-20 (configuración del código en base de datos), supuestos y tres riesgos.
  - F0 `03`: cinco filas nuevas en la matriz y el ajuste del manager en "Editar número de inventario"; regla de implementación; RF-03, RF-05 (agente y P-15), RF-08, RF-09 y RF-11; sección RF-05 · P-17; flujo 3.12 y wireframe 5.6.
  - F0 `04`: fila RF-05 · P-17 en el backlog y el plan por bloques P17-1 a P17-7 en §4.
  - `docs/especificacion.md`: decisión transversal P-17.
- **Archivos:** los cuatro de F0, `docs/especificacion.md` y este archivo. Proyecto completo: 384 pruebas OK.
- **Decisiones de Paulo:**
  - El traslado es inmediato al confirmar; el responsable anterior recibe correo y puede disputarlo, y un admin lo resuelve.
  - Un equipo retirado, descontinuado o en mantenimiento se asigna igual y se avisa a los admins. Es una excepción a RF-08 solo para el escaneo.
  - La configuración del código vive en una pantalla del superadmin, no en una variable de entorno.
  - El manager asigna códigos solo en su localización exacta; los equipos sin ubicación los resuelve un admin.
- **Decisiones por defecto (Claude, aceptadas):**
  - Con varias ubicaciones se usa `Employee.Location`; solo queda "pendiente de ubicación" si no tiene ninguna.
  - El tope de 3 cuenta computadores y tablets y aplica solo al escaneo.
  - Los avisos van a `can_manage_assets` y la disputa dura 7 días.
  - El equipo dado de alta por escaneo usa la marca "Pending review" hasta tener código.
  - El traslado espera confirmación solo mientras el ticket está vigente (30 minutos).
- **Siguiente:** bloque P17-1, el modelo y la migración `0009`.

## 2026-12-22 · Inventario de software, paso 7 (P-18)

- **Qué se hizo:** casos de prueba del software instalado. No se tocó código.
  - F0 `05`:
    - la línea de estado suma P-15, P-16 y P-18;
    - datos de prueba de software (§2);
    - fila RF-04 · P-18 en la matriz por RF (§3);
    - casos de seguridad SEC-24 a SEC-27 (§4): manager o supervisor sin acceso, empleado después de la devolución, autoescaneo rechazado que no toca la lista y más de 1500 programas;
    - pasos 2 y 8 del guion UAT (§8).
  - F5 `uat-checklist.csv`: UAT-63 a UAT-68, para autoescaneo, captura de TI, buscador y paginación, manager o supervisor sin acceso, devolución y admin de solo lectura.
- **Archivos:** `docs/assets-inventory/F0/05-plan-pruebas-uat.md` y `docs/assets-inventory/F5/uat-checklist.csv`. Proyecto completo: 384 pruebas OK.
- **Decisiones:**
  - Los casos UAT van también en el checklist de F5, como los de P-15, para que entren en la prueba manual en Windows.
  - El caso de History y PDF sin nombres de programas quedó dentro de UAT-66. En su lugar, UAT-68 prueba que el admin de solo lectura ve el software de todos.
- **Siguiente:** documentar P-17 en F0 `01` y `06`, cerrar P-07 y armar el plan por bloques.

## 2026-12-22 · Inventario de software, paso 6 (P-18)

- **Qué se hizo:** documentación del software instalado. No se tocó código.
  - `docs/contexto/assets.md`: pestaña "Software", modelo `ComputerSoftware`, fila de permisos, campo `software[]` de la captura, `Read-Software`, autoescaneo y riesgos 18 (hereda los riesgos 1, 15 y 16) y 19 (nombres de programas sin filtrar en `AssetAuditLog.after`).
  - F0 `02`: §4.7 `ComputerSoftware`, notas en §4.3, §4.6 y §8.1, payload de §7.2 y §7.4, migración `0008` y diagrama.
  - F0 `03`: fila de la matriz, regla de implementación, RF-04 · Software instalado, RF-05, RF-11, flujos 3.2 y 3.11 y wireframe 5.2.
  - F0 `06`: P-18 como decisión cerrada, HTTPS y acta.
  - Guías `.md` en español e inglés: subsección "Ver el software instalado" y resumen en History para el administrador; pestaña, escaneo y pregunta frecuente para el empleado; aclaración de visibilidad para supervisor y gerente.
- **Archivos:** los cuatro de arriba y los 8 `.md` de `docs/guias/assets/`. Proyecto completo: 384 pruebas OK.
- **Decisiones:**
  - Solo se actualizaron los `.md` de las guías. Los `.docx` y las capturas quedan pendientes porque necesitan la skill `guia-usuario`.
  - Se corrigieron los enlaces a `models.py` del contexto, que la `ComputerSoftware` desplazó 24 líneas. Los de `services.py` y `views.py` quedan como pendiente.
  - En F0 `02` y `03` el estado ahora lista P-15 y P-18; `02` no listaba P-15 aunque ya lo documentaba.
  - No consta en el repo si P-18 lo pidió el cliente; F0 `06` no dice quién lo decidió.
- **Siguiente:** paso 7, casos UAT nuevos en F0 `05`.

## 2026-12-22 · Inventario de software, paso 5 (P-18)

- **Qué se hizo:** la pantalla del equipo muestra el software instalado.
  - Pestaña "Software" en el detalle de computadoras y tablets, entre Technical y History. Solo aparece si `permissions.can_view_software` lo permite.
  - Muestra el total de programas, la fecha y el origen de la última captura, un buscador (`software_q`, por nombre, versión o fabricante) y una tabla Name, Version, Publisher e Installed de 10 filas por página (`software_page`). Hay mensajes para "sin captura" y "sin coincidencias".
  - La pestaña se abre con `software_page`, `software_q` o `tab=software`, y cede ante Technical y History.
  - `selectors.visible_changed_fields` quita la clave `software` de `changed_fields` cuando el usuario no puede ver el software. Se usa en la pestaña History y en el PDF técnico.
- **Archivos:** `app/assets/views.py`, `selectors.py`, `reports.py`, `app/templates/assets/asset_detail.html` y `tests_software.py` (10 pruebas nuevas, `SoftwareTabViewTests`). Proyecto completo: 384 pruebas OK.
- **Decisiones:**
  - **Filtración en History:** la prueba del manager mostró que History y el PDF técnico enseñaban a cualquiera que viera el historial los nombres de programas guardados en `AssetVersion.changed_fields`. Se ocultan al mostrar; lo guardado no cambia.
  - **Parámetros heredados:** `_pager` conserva los demás parámetros de la URL. Si se busca en Software y luego se pagina otra tabla, la página vuelve a abrir en Software, igual que ya pasa con `tab=technical`. Se deja así.
- **Base local:** se borró el equipo DEMO-PC (activo 20) con sus 14 entradas de auditoría, 4 tickets, 2 movimientos, 1 asignación, 4 versiones y su ficha técnica. La auditoría se enlaza por `entity_type` y `entity_id`, no por una llave al equipo.
- **Siguiente:** paso 6, documentación.

## 2026-12-22 · Inventario de software, paso 4 (P-18)

- **Qué se hizo:** la regla de quién ve el software de un equipo y la consulta que lo lee. La pantalla todavía no lo muestra.
  - `permissions.can_view_software(user, asset)`: lo ven los admins (superadmin, admin de solo lectura e `is_staff`) y el empleado activo con asignación sin `returned_at`.
  - `selectors.software_for_asset(user, asset, search=None)`: devuelve el software del equipo ordenado por nombre, o un queryset vacío sin permiso. El buscador filtra por nombre, versión o fabricante, sin distinguir mayúsculas; los espacios solos no filtran.
- **Archivos:** `app/assets/permissions.py`, `selectors.py` y `tests_software.py` (13 pruebas nuevas, `SoftwareVisibilityTests`). Proyecto completo: 374 pruebas OK.
- **Decisiones:**
  - Managers y supervisores no ven el software de los equipos de su ubicación. Solo lo ven si el equipo está asignado a ellos mismos.
  - El empleado deja de verlo en cuanto se registra la devolución.
  - La paginación de 10 filas va en la vista del paso 5, no en el selector.
- **Siguiente:** paso 5, la pestaña "Software" en `asset_detail.html`.

## 2026-12-22 · Inventario de software, pasos 1 a 3 (P-18)

- **Qué se hizo:** los dos scripts de Windows, el autoescaneo y la captura de TI, leen el software instalado del registro y el servidor lo guarda por equipo. La pantalla todavía no lo muestra.
  - **Paso 1:** modelo `ComputerSoftware` (equipo, nombre, versión, fabricante, fecha de instalación, origen, fecha de captura) y migración `0008`.
  - **Paso 2:** `services.py` acepta `software` en `capture_asset` y `self_scan_capture`.
  - **Paso 3:** `Read-Software` en `READ_COMPUTER_LINES`; versiones `self-scan-1.1` e `it-capture-1.1`. Probado en un Windows real: 27 programas, JSON de 8 KB, todos aceptados por el servidor.
- **Archivos:** `app/assets/models.py`, `migrations/0008_computersoftware.py`, `services.py`, `self_scan_script.py`, `capture_script.py` y `tests_software.py` (19 pruebas). Proyecto completo: 361 pruebas OK.
- **Decisiones:**
  - **Modelo propio**, no un campo JSON, para poder buscar y reportar por programa.
  - **Alcance:** se lee en los dos scripts. Lo ven solo los admins y el empleado que tiene el equipo asignado hoy.
  - **Lectura en Windows:** se leen las claves `Uninstall` de HKLM 64 y 32 bits y de HKCU. Se descartan componentes del sistema, parches y duplicados. No se usa `Win32_Product`.
  - **Reemplazo de la lista:** cada captura reemplaza la lista. Sin el campo `software`, o si la lectura falla, se conserva la anterior; una lista vacía la borra.
  - **Validación:** los textos se recortan en vez de rechazar la captura; más de 1500 programas sí se rechaza.
  - **Historial:** `AssetVersion` y la auditoría guardan solo un resumen (conteo, agregados y quitados, hasta 50 nombres). `raw_payload` ya no guarda la lista.
  - **Migraciones:** el software va antes que P-17 y ocupa la `0008`; P-17 empieza en la `0009`.
  - **Riesgos heredados:** los riesgos 1 y 16 de `docs/contexto/assets.md` y la falta de HTTPS también aplican a la lista de software.
- **Nota técnica:** `makemigrations` dentro del contenedor necesita `--user "$(id -u):$(id -g)"` para poder escribir en `app/`.
- **Siguiente:** paso 4 en una sesión nueva.

## 2026-12-22 · Respuestas del cliente a P-17

- Se anotaron las 26 respuestas en `docs/assets-inventory/F0/07-p17-respuestas-cliente.md`. Nada implementado.
- **Lo principal:** la función queda permanente, sin modo campaña. No habrá HTTPS. Solo equipos Windows por ahora, y tablets Android en una fase siguiente. Se avisa a A por correo y A puede disputar el traslado, que resuelve un admin. Máximo 3 equipos por persona. Se agrega una advertencia de que el equipo es propiedad de la empresa. Si el usuario no tiene ubicación, el equipo se asigna marcado como pendiente de ubicación. El código de inventario se genera solo si está habilitado en configuración, con un formato configurable; si no, se digita a mano. Lo asignan managers y admins.
- **Seeds:** hay una sola categoría `COMPUTER`; el tipo de equipo necesitaría un campo nuevo en `ComputerAssetDetail`.
- **Puntos cerrados en la misma sesión:** se rechaza el escaneo desde una máquina virtual; el script no se firma por ahora; se capturan monitores y periféricos como información del equipo, sin crearlos como activos; se usa la categoría `COMPUTER` con el tipo de equipo como característica (campo nuevo en `ComputerAssetDetail`).
- **Archivos:** `docs/assets-inventory/F0/07-p17-respuestas-cliente.md` y `docs/avance.md`.
- **Siguiente:** documentar P-17 en F0 y armar el plan por bloques.

## 2026-12-22 · Onboarding, análisis de P-17 y guías de usuario

- **P-17:** análisis del requerimiento del cliente. Los usuarios escanean su computadora para levantar el inventario desde cero. Si el equipo no existe, se crea y queda asignado a quien escanea. Si es de otro, se pide confirmación para el traslado a su tarjeta de responsabilidad. El código de inventario se asigna después, desde el sistema. Choca con P-15, D-05, la regla de asignar solo con número de inventario y la matriz de permisos. Propuesta: código pendiente al escanear y generación de códigos en lote por un admin. 26 preguntas abiertas para el cliente. Nada implementado.
- **Guías:** commit `409def8`, con las guías por rol en español e inglés en `docs/guias/assets/` (md, docx y capturas). Ya está en el remoto.
- **Flujo de sesiones de Claude Code:**
  - se fusionó `CLAUDE.md`, que sigue fuera de git;
  - se crearon `docs/especificacion.md` (índice hacia `docs/contexto/` y F0) y esta bitácora.
  - Se corrigió en `CLAUDE.md` la regla de facturación: usa solo el snapshot `emp_rate` y factura 0 si falta (`app/workOrder/views.py`, `_billing_rate`).
- **Fuera del repo:** en el CLAUDE.md global se agregaron Conventional Commits en el idioma de cada repo y el idioma de cada CLAUDE.md; `onboard.md` ahora propone commits con esa convención.
- **Siguiente:** recibir las respuestas de P-17.

## 2026-12-16 a 2026-12-18 · Ajustes del módulo assets

Resumen tomado de `git log`, sin bitácora en su momento:

- **Captura por agente:** borradores marcados para revisión, script de captura para TI y vencimiento y renovación de tokens (`ef25ae1`, `583a3ba`, `bf17f84`, `91e7da2`).
- **Permisos y auditoría:**
  - auditoría y versión al editar (`a2541f6`, `3cfe67c`);
  - quién puede otorgar el permiso de costo (`5a29f94`);
  - managers limitados a su ubicación (`e26a58c`);
  - solo lectura sin costo (`b261b53`, `249866e`).
- **Interfaz:** diseño del dashboard aplicado a todo el módulo, tablas compactas, paginación a 10 filas y errores de formulario bajo su campo (`9c2283c`, `5a6f860`, `1cae54c`, `779db6a`).
- **Rendimiento:** búsqueda de órdenes bajo demanda en la recepción de consumibles (`de7d5d8`, `56266a8`).

## 2026-12-16 · Autoescaneo del equipo asignado (P-15/P-16)

- Se implementó en 5 bloques, cada uno aprobado por el usuario:
  1. modelo `CaptureTicket`, migración `0004`, ajuste `ASSETS_SELF_SCAN_ENABLED` y pruebas en `app/assets/tests_self_scan.py`;
  2. servicios (`75d225b`);
  3. vistas, script de Windows y consulta de estado en My Assets (`6242b81`);
  4. prueba manual en Windows: éxito y serial distinto verificados. Cambios extra: modales de resultado, redirección a la pestaña técnica a los 10 s y un solo ticket pendiente por usuario y activo, con "Cancel scan" (`b9ed06a`);
  5. documentación (`f8b0e73`); los archivos de `docs/contexto/` van en `ac95e16`.
- **Decisiones:**
  - **Alcance:** solo equipos asignados al usuario, sin crear activos. El botón está solo en My Assets de escritorio; los usuarios solo móviles quedan fuera por ahora.
  - **Ticket:** de 30 minutos y de un solo uso, consumido aunque haya rechazo; máximo 10 por hora. Los usuarios de solo lectura pueden escanear lo suyo.
  - **Configuración:** el ajuste viene encendido por defecto; funciona sobre HTTP (HTTPS es recomendado, no obligatorio); My Assets consulta el estado cada 3 s.
  - **Activo sin serial registrado:** se rechaza (`serial_missing`).
- **Pendiente:** prueba manual de "Cancel scan" y UAT-45 a UAT-57 en staging. El usuario `selfscan_test` y el activo 17 solo existen en la base local.
