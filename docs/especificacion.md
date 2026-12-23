# Wiring Connection Admin: especificación

Índice de cómo funciona el sistema hoy. El detalle vive en `docs/contexto/` (un archivo por módulo, con citas al código) y, para inventario de activos, en `docs/assets-inventory/`. Aquí no se repite: solo se apunta. El código prevalece si hay diferencias. Los pendientes viven en `docs/avance.md`.

## Propósito

Sistema interno de Wiring Connection para gestionar órdenes de trabajo, producción diaria de cuadrillas (web y móvil), payroll y facturación, más un módulo de inventario de activos (computadores, tablets, vehículos, uniformes, mobiliario y consumibles).

## Usuarios y roles

- Los roles son flags booleanos en `Employee`: `is_superAdmin`, `is_admin`, `is_manager`, `is_supervisor`, `is_read_only`, `is_asset_cost_manager` y `is_mobile`. No se usan grupos de Django.
- El acceso se limita por ubicación (`Employee.Location` y `employeeLocation`); el manager actúa solo en su ubicación exacta.
- Modelo completo de roles: [contexto/workorder-catalogos.md](contexto/workorder-catalogos.md), sección "Modelo de roles del sistema".
- Matriz de permisos de activos: [assets-inventory/F0/03-permisos-reglas-flujos.md](assets-inventory/F0/03-permisos-reglas-flujos.md).

## Módulos y reglas de negocio

| Módulo | Archivo |
|---|---|
| Órdenes de trabajo | [contexto/workorder-ordenes.md](contexto/workorder-ordenes.md) |
| Producción diaria web | [contexto/workorder-produccion-diaria.md](contexto/workorder-produccion-diaria.md) |
| Payroll | [contexto/workorder-payroll.md](contexto/workorder-payroll.md) |
| Facturación | [contexto/workorder-facturacion.md](contexto/workorder-facturacion.md) |
| Catálogos y roles | [contexto/workorder-catalogos.md](contexto/workorder-catalogos.md) |
| Móvil (`DailyMob`, timesheets) | [contexto/mobile.md](contexto/mobile.md) |
| Login, home y configuración | [contexto/authentication.md](contexto/authentication.md) |
| Inventario de activos | [contexto/assets.md](contexto/assets.md) y [assets-inventory/F0/](assets-inventory/F0/README.md) |
| Utilidades (tarifas, correo) | [contexto/utils.md](contexto/utils.md) |

Cómo se conectan los módulos y los riesgos prioritarios: [contexto/README.md](contexto/README.md).

## Entidades principales

- Núcleo: `workOrder`, `Daily`, `DailyEmployee`, `DailyItem`, `period`, `payroll`, `item`, `itemPrice`, `Locations`, `Employee`, `woEstimate`, `woInvoice`.
- Móvil: `DailyMob` y su auditoría de estado `DailyMobStatusAudit`.
- Activos: `Asset`, `AssetAssignment`, `Warehouse`, `WarehouseMovement`, `ComputerAssetDetail`, `ComputerSoftware` (software instalado por equipo), `CaptureDevice`, `CaptureTicket`, `AssetAuditLog`. Diccionario de datos: [assets-inventory/F0/02-modelo-datos.md](assets-inventory/F0/02-modelo-datos.md).

## Integraciones

- Correo por la API HTTP de Brevo: [contexto/utils.md](contexto/utils.md).
- Captura de equipos: agente Windows externo (`POST /assets/api/capture/`) y autoescaneo desde My Assets (`POST /assets/api/self-scan/`) y alta o traslado por escaneo (`POST /assets/api/register-scan/`, script `register-scan-1.0`, P-17; botón "Scan a computer", confirmación del traslado y "Dispute transfer" en My Assets; filtro "Scan alerts", "Mark reviewed" y pantalla de resolución de disputas para admins, con avisos por correo vía `assets/notifications.py`; código de inventario configurable en "Inventory Codes" y ubicación pendiente en la ficha): [contexto/assets.md](contexto/assets.md). Desde `self-scan-1.1` e `it-capture-1.1`, ambos scripts envían también el software instalado (campo `software`). Desde `it-capture-1.2`, `self-scan-1.2` y `register-scan-1.1` envían la marca y el modelo, que solo llenan los campos vacíos del activo (Paulo, 2026-12-23).
- PDF con xhtml2pdf y reportlab; Excel con xlwt.

## Decisiones

- Inventario de activos: decisiones técnicas D-xx en [assets-inventory/F0/01-alcance-y-decisiones.md](assets-inventory/F0/01-alcance-y-decisiones.md) y decisiones del cliente P-xx en [assets-inventory/F0/06-pendientes-y-aprobacion.md](assets-inventory/F0/06-pendientes-y-aprobacion.md).
- Decisiones transversales (fecha, decisión y razón):
  - 2026-12-22: `CLAUDE.md` y `.claude/` se quedan fuera de git; otra persona trabaja en el repo con sus propias reglas.
  - 2026-12-22: los commits van en inglés con Conventional Commits y el push siempre se confirma antes.
  - 2026-12-23: los modales de My Assets usan el formato estándar del sistema (encabezado con título y X, pie con "Cancel"/"Close" en `btn-danger` y la acción en `btn-primary`), a pedido de Paulo. Razón: tenían un estilo propio con íconos de color que no se parecía al resto de la aplicación. Los modales nuevos siguen ese mismo formato, con el botón de la acción antes del rojo, como en los formularios de `assets` y en los modales del sistema antiguo.
  - 2026-12-23: código de inventario y ubicación pendiente de P-17 (P17-6). Solo un `is_superAdmin` configura el código; el generado salta los números en uso y el digitado debe ser único; asignarlo quita "Pending review". La ubicación pendiente la completa un admin con cualquier localización activa. Razón: un empleado sin `Employee.Location` puede no tener otra localización disponible, y el código no debe chocar con números cargados a mano.
  - 2026-12-23: avisos de escaneo de P-17. El aviso de un equipo retirado, descontinuado o en mantenimiento asignado por escaneo se guarda en `Asset.scan_alert` y lo limpia un admin con "Mark reviewed". Razón: la auditoría sola no permite saber qué avisos ya se atendieron. Los correos se envían después del commit y un fallo de Brevo no deshace la operación. Al resolver una disputa se avisa a los dos usuarios, a pedido de Paulo.
  - 2026-12-22: inventario de software (P-18). Se guarda en el modelo propio `ComputerSoftware`, para poder buscar y reportar por programa. Lo leen los dos scripts, y lo ven solo los admins y el empleado con el equipo asignado hoy, porque es información interna del equipo. Managers y supervisores no lo ven aunque el equipo sea de su ubicación; la regla está en `permissions.can_view_software`. Detalle en `docs/avance.md`.
  - 2026-12-22: el resumen de software que guarda `AssetVersion.changed_fields` (hasta 50 nombres) se oculta en History y en el PDF técnico a quien no puede ver el software, con `selectors.visible_changed_fields`. Razón: sin ese filtro, un manager veía nombres de programas en el historial. Lo guardado en la base no cambia.
  - 2026-12-22: alta y traslado de computadores por escaneo (P-17). El escaneo del usuario puede crear un computador y asignárselo, o trasladarle uno de otro usuario en el acto, con correo al anterior, disputa de 7 días y resolución por un admin. Cambia D-05 (código generado según una pantalla de configuración del superadmin), la regla de P-15 "nunca crea activos", la de no asignar sin número de inventario y RF-08. Razón: el cliente quiere levantar el inventario de computadores desde cero con el escaneo de cada usuario. Sin HTTPS, por decisión del cliente. Detalle en F0 `03` RF-05 · P-17 y plan en F0 `04`.

## Por confirmar

- Cada archivo de `docs/contexto/` termina con su sección "Sin confirmar". Los temas que se repiten entre módulos están en [contexto/README.md](contexto/README.md), sección "Puntos sin confirmar".
- Pendientes del cliente para activos (P-05, P-08 a P-12, P-14): [assets-inventory/F0/06-pendientes-y-aprobacion.md](assets-inventory/F0/06-pendientes-y-aprobacion.md).
