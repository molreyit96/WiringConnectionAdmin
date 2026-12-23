# F0 · Plan de pruebas y UAT

**Alcance:** validar los 16 RF y 6 RNF del documento `DOC-ACT-REQ-001` v1.0.  
**Responsable:** desarrollador único + cliente/QA durante UAT.  
**Rama:** `feature/asset-inventory`.  
**Estado:** Actualizado con decisiones P-01, P-02, P-03, P-04, P-06, P-13, P-15, P-16, P-17 y P-18.

## 1. Estrategia

| Nivel | Qué valida | Cuándo |
|---|---|---|
| Unitarias | Servicios, validaciones, estados, cálculos, permisos | F2–F4 |
| Integración | Formularios, vistas, URL, templates, exportaciones | F3–F4 |
| Seguridad/permisos | Acceso por rol, costo oculto, token de agente, rechazo server-side, auditoría de denegación | F3–F5 |
| Integridad | Duplicados, asignación única, stock no negativo, concurrencia | F2–F5 |
| Rendimiento | Listados paginados, índices, tiempos con volumen | F4 |
| Compatibilidad | Chrome, Edge, Firefox; responsive; agente/no agente | F4–F5 |
| UAT | Criterios de aceptación con cliente | F5 |

## 2. Datos de prueba mínimos

> Los datos de esta sección se cargan con `python manage.py seed_assets_uat --confirm`. Ver `docs/assets-inventory/F5/seed-staging-uat.md`.

- Empleados:
  - Super Admin activo con `is_asset_cost_manager=True`.
  - Admin activo con `is_asset_cost_manager=False`.
  - Manager con localización exacta.
  - Supervisor en otra localización exacta.
  - Usuario final con activos y uniformes asignados.
  - Usuario solo lectura / RRHH.
  - Empleado inactivo con activo pendiente de devolución.
  - Empleado inactivo con `termination_date` válido y otro con valor inválido.
- Localizaciones:
  - Dos localizaciones independientes, sin relación padre/hijo.
  - Localización adicional para empleado mediante `employeeLocation`.
- Bodegas:
  - Central.
  - Subbodega secundaria con `parent`.
  - Bodega de descontinuados.
- Categorías:
  - Computador, tablet, periférico, mobiliario, uniforme, vehículo.
- Activos:
  - Computador con ficha técnica completa.
  - Computador con ficha incompleta.
  - Activo sin serial.
  - Activo con inventario manual.
  - Activo descontinuado.
  - Activo dado de baja.
  - Vehículo con placa/VIN y documentos por vencer.
  - Computador asignado con software capturado; tablet sin captura de software.
- Uniformes:
  - Cuatro unidades serializadas: dos tallas, dos lotes, códigos únicos.
  - Unidad disponible, una asignada y una sustituida.
  - Caso de reposición con prenda anterior devuelta.
- Consumibles:
  - Material propio y de tercero.
  - Mismo material recibido de proveedor A y proveedor B.
  - Lote con stock bajo y lote con saldo suficiente.
  - Proyecto/orden de trabajo asociado.
- Agente:
  - Dispositivo con token activo.
  - Dispositivo con token revocado.
  - Payload completo, incompleto y con `serial_number` coincidente.
  - Payload con `software[]`: lista normal, lista vacía, sin el campo, con nombres duplicados o textos largos y con más de 1500 programas.
- Alta y traslado por escaneo (P-17), en Windows 10/11:
  - Un computador físico que no esté registrado, uno registrado sin asignar y uno asignado a otro empleado (A) de otra localización.
  - Un computador retirado o descontinuado con serial real.
  - Una máquina virtual de Windows.
  - Un empleado con 3 computadores o tablets asignados y otro sin `Location`.
  - Dos usuarios con correo real para recibir los avisos de Brevo, y un superadmin para la configuración del código.

## 3. Matriz de pruebas por RF

| RF | Casos críticos | Resultado esperado |
|---|---|---|
| **RF-01** | Crear/editar/inactivar categoría; crear activo con foto; serial duplicado; activo sin bodega | Categoría inactiva no borra activos; serial duplicado rechazado; activo nuevo `available` con bodega |
| **RF-02** | Alta manual de monitor/periférico sin CPU/RAM; faltante obligatorio; duplicado | Ficha se crea sin datos técnicos; errores claros; activo queda en bodega central |
| **RF-03** | Inventario manual; duplicado; intento de edición por manager/usuario; baja y reutilización; uniforme con `uniform_code` | Obligatorio cuando la categoría lo exige; único; solo admin/superAdmin edita; no se reutiliza; uniforme no exige inventario por defecto |
| **RF-04** | Ficha incompleta; origen manual/agent; export PDF; costo oculto | Ficha se crea y completa; origen visible; PDF legible; costo no aparece sin flag |
| **RF-04 · P-18** | Captura con software por agente y por autoescaneo; captura sin `software`; lista vacía; más de 1500 programas; textos largos y duplicados; pestaña con búsqueda y paginación; equipo sin captura; manager o supervisor de la localización; empleado tras la devolución; History y PDF técnico | Cada captura reemplaza la lista con su origen; sin el campo se conserva la anterior; lista vacía la borra; más de 1500 programas rechaza la captura completa; textos recortados y duplicados descartados; pestaña solo para admins y el asignado actual; managers y supervisores sin pestaña ni nombres de programas en History o PDF |
| **RF-05** | Token activo/revocado; agente disponible/ausente; payload incompleto; serial coincide; `asset_id`; auditoría | Crea/actualiza ficha; fallback manual; usuario corrige; token revocado rechazado; auditoría con dispositivo/fecha |
| **RF-05 · P-15** | Ticket vigente/vencido/usado; equipo no asignado; asignación cerrada antes de la captura; serial distinto o genérico; activo sin serial; `asset_id` distinto al del ticket; campos vacíos; límite de tickets; segundo escaneo con un ticket pendiente; cancelación y archivo cancelado; función deshabilitada | Solo actualiza la ficha del equipo propio; nunca crea activos; los rechazos dejan auditoría `denied`; campos con valor no se borran; origen `self_scan` visible; serial distinto muestra el mensaje de P-16 con ambos seriales; activo sin serial registrado se rechaza con `serial_missing`; My Assets muestra el resultado sin recargar, con modal de éxito (redirige al detalle en 10 s) o de error; un solo ticket pendiente por equipo |
| **RF-05 · P-17** | Advertencia de propiedad; equipo no registrado, sin asignar, propio y de otra persona; confirmar y rechazar el traslado; vencimiento de la confirmación; traslado entre localizaciones; disputa dentro y fuera de los 7 días; confirmar y revertir; equipo retirado, descontinuado, en mantenimiento o inactivo; máquina virtual; serial genérico; tope de 3; sin `Employee.Location`; configuración del código; código generado, digitado y duplicado; manager dentro y fuera de su localización | Alta en `COMPUTER` con "Pending review" y asignación en la misma transacción; sin confirmar no cambia nada; correo a quien tenía el equipo; disputa solo por esa persona y en plazo; reversión a la localización anterior; avisos en "Scan alerts" hasta "Mark reviewed"; rechazos con auditoría `denied`; "Pending location" solo para admins; código único que quita "Pending review"; configuración solo del superadmin. AC-05.17 a AC-05.30 en F0 `04` |
| **RF-06** | Upgrade; nueva versión; cambio de bodega/empleado; inventario intacto | Nueva versión con snapshot/diff; historial visible; inventario y asignaciones no cambian |
| **RF-07** | Bodega central; entrada/salida/transferencia; activo no disponible; filtros | Movimientos con motivo/usuario/fecha; no asignable; filtros por categoría/marca/modelo/inventario; sin FK a Locations |
| **RF-08** | Mover a descontinuados; intento de asignación; baja definitiva; export | No asignable; motivo/fecha/usuario; distinción descontinuado/baja; export correcto; subbodega por `Warehouse.parent` |
| **RF-09** | Activo disponible; empleado inactivo; doble asignación; localización default/adicional | Solo disponibles/activos; una asignación activa; localización exacta; estado `assigned`; sin hijos |
| **RF-10** | Cerrar asignación; devolver; reasignar; pendientes de inactivos; fecha inválida | Historial completo; devolución a bodega; reasignación atómica; reporte de pendientes robusto |
| **RF-11** | Usuario final ve solo sus activos; intento de ver costo; intento de editar inventario | Solo propios; sin costo/proveedor; sin acciones de edición; responsive |
| **RF-12** | Asignar flag de costo; matriz de roles; costo en HTML/PDF/Excel; intento de modificar costo/inventario | Costo visible solo con `is_asset_cost_manager`; sin auto-concesión; export sin costo; rechazo server-side; log de denegación |
| **RF-13** | Auditoría de altas/ediciones/asignaciones/bajas/costo/captura; reportes; export | Trazabilidad completa con before/after; filtros; PDF/Excel; sin costo para no autorizados |
| **RF-14** | Crear unidad serializada; asignar; devolver; reponer; baja de empleado | Código único; asignación a activo; pendientes; historial por empleado/prenda; sin stock por cantidad |
| **RF-15** | Placa/VIN duplicados; asignación con km; devolución con km; vencimientos; estados | Únicos; historial de km; alertas; estados válidos; reporte por localización/estado |
| **RF-16** | Material propio/tercero; proveedor A/B para el mismo material; recepción; consumo; devolución; stock mínimo | Saldo correcto; no negativo; conciliación; alerta; múltiples proveedores por material; reporte sin depreciación |

## 4. Pruebas de seguridad y costo

| ID | Escenario | Resultado esperado |
|---|---|---|
| SEC-01 | Acceso a `/assets/` sin sesión | Redirección a login |
| SEC-02 | Usuario final intenta abrir ficha de otro empleado | 403 o 404; sin datos |
| SEC-03 | Manager consulta localización fuera de su alcance exacto | Sin resultados; no aplica herencia de hijos |
| SEC-04 | Manager intenta crear/editar activo | 403; auditoría de denegación |
| SEC-05 | Usuario sin `is_asset_cost_manager` abre pestaña costo | Pestaña no visible; endpoint rechaza |
| SEC-06 | Usuario sin flag intenta POST de costo | Rechazo server-side; log |
| SEC-07 | Export PDF/Excel como no autorizado | Sin columnas ni valores de costo |
| SEC-08 | Solicitud GET para desasignar | Rechazada; solo POST |
| SEC-09 | Endpoint de agente sin token | 401/403 |
| SEC-10 | Payload de agente con campos inesperados | Rechazo o descarte seguro; auditoría |
| SEC-11 | Token de dispositivo revocado o inactivo | 401/403; sin actualización |
| SEC-12 | Payload de agente incluye `inventory_number` o costo | Rechazo o descarte; no modifica esos campos |
| SEC-13 | Admin sin flag intenta ver/editar costo | Rechazo; el rol admin no concede costo automáticamente |
| SEC-14 | Usuario intenta asignar flag de costo sin administrar roles | 403; log de denegación |
| SEC-15 | Usuario pide ticket de autoescaneo para un activo no asignado a él (incluido un admin) | 403/404; sin ticket; auditoría `denied` |
| SEC-16 | Pedir ticket por GET | Rechazado; solo POST con CSRF |
| SEC-17 | Reusar un ticket ya usado o vencido | 401; sin cambios |
| SEC-18 | Captura con ticket válido pero serial distinto o genérico | Rechazo; ficha intacta; ticket consumido; auditoría `denied` persistida |
| SEC-19 | Captura con ticket válido y `asset_id` de otro activo | Rechazo; sin cambios |
| SEC-20 | Payload de autoescaneo con `inventory_number`, costo o campos inesperados | Rechazo; sin cambios |
| SEC-21 | Asignación devuelta entre la emisión del ticket y la captura | Rechazo; sin cambios |
| SEC-22 | Más de 10 tickets por hora del mismo usuario | Rechazo con mensaje; sin ticket nuevo |
| SEC-23 | Consultar el estado de un ticket de otro usuario | 404; sin datos |
| SEC-24 | Manager o supervisor abre un computador de su localización asignado a otro empleado | Sin pestaña "Software", también con `?tab=software`; sin nombres de programas en History ni en el PDF técnico |
| SEC-25 | Empleado abre el equipo después de registrada la devolución | Pestaña "Software" no visible; sin datos |
| SEC-26 | Autoescaneo rechazado (serial distinto o archivo ya usado) que trae `software[]` | Lista de software anterior intacta |
| SEC-27 | Captura con más de 1500 programas | Rechazo de toda la captura; ficha y lista de software sin cambios |
| SEC-28 | Pedir el archivo "Scan a computer" sin aceptar la advertencia de propiedad | 400 `ownership_not_confirmed`; sin ticket; auditoría `denied` |
| SEC-29 | Usar un ticket de autoescaneo (P-15) en `/assets/api/register-scan/`, o enviar `asset_id` | 401 `invalid_ticket` o 400 `invalid_payload`; sin cambios |
| SEC-30 | Confirmar el traslado o consultar el estado con el ticket de otro usuario | 404; sin cambios |
| SEC-31 | Disputar un traslado sin haber tenido el equipo | 404; auditoría `denied` |
| SEC-32 | Manager, supervisor o admin read-only intenta resolver una disputa, marcar un aviso o completar la ubicación | 403; sin cambios |
| SEC-33 | Admin sin `is_superAdmin` abre o envía la configuración del código | 403; sin cambios (la vista corta antes del servicio, como el resto de denegaciones de vista) |

## 5. Pruebas de integridad y concurrencia

| ID | Escenario | Resultado esperado |
|---|---|---|
| INT-01 | Dos usuarios asignan el mismo activo | Solo una asignación activa; la segunda recibe error |
| INT-02 | Serial duplicado | Rechazo de base de datos y mensaje de formulario |
| INT-03 | Inventario duplicado | Rechazo |
| INT-04 | Placa/VIN duplicados | Rechazo |
| INT-05 | Consumo mayor al stock | Rechazo; saldo no negativo |
| INT-06 | Asignar uniforme ya asignado | Rechazo; debe devolverse o reponerse primero |
| INT-07 | Activo sin bodega/estado | Rechazo de validación |
| INT-08 | Reasignación simultánea | Transacción atómica; sin doble historial activo |
| INT-09 | `uniform_code` duplicado | Rechazo |
| INT-10 | Mismo material y lote con proveedor distinto | Permitido; lote diferenciado por proveedor |
| INT-11 | Dos bodegas centrales activas | Rechazo por constraint |
| INT-12 | Reposición sin cerrar asignación anterior | Rechazo; la operación debe ser atómica |
| INT-13 | `termination_date` inválido en reporte | Reporte no falla; muestra "sin fecha válida" |
| INT-14 | El equipo cambia de manos entre el escaneo y "Confirm transfer" | Rechazo `transfer_changed`; sin traslado |
| INT-15 | Dos códigos generados al mismo tiempo | Códigos distintos; `next_number` avanza sin repetir (`select_for_update`) |
| INT-16 | Código generado que ya usa otro activo | Se salta al siguiente libre |
| INT-17 | Revertir una disputa cuando el equipo ya cambió de manos o la persona anterior está inactiva | Rechazo; sin cambios; auditoría `denied` |

## 6. Pruebas de rendimiento

- Listado de 1.000 activos con paginación.
- Búsqueda por inventario, serial y placa.
- Reporte por localización/estado/categoría.
- Exportación PDF/Excel con 1.000 filas.
- Consumibles con 500 lotes, 20 proveedores y 5.000 movimientos.
- Uniformes con 2.000 unidades serializadas.
- Criterio inicial: listados paginados en menos de 2 segundos en staging; reportes en menos de 10 segundos.

## 7. Pruebas de compatibilidad

- Chrome actual.
- Edge actual.
- Firefox actual.
- Resolución de escritorio y móvil para "Mis activos".
- Windows 10/11 con agente; Windows sin agente; navegador sin agente.
- Captura automática con datos incompletos.
- Token de agente revocado durante una sesión.

## 8. UAT con cliente

### Preparación

- Ambiente staging con datos de prueba y roles reales.
- Checklist de la matriz de validación.
- Guion de demostración por RF.
- Usuarios de prueba por rol, incluyendo admin sin flag de costo.
- Datos de ejemplo de uniformes serializados, vehículos, proveedores y consumibles.

### Guion

1. Registrar categoría y activo manual.
2. Completar ficha técnica y simular captura automática con token activo; revisar la pestaña Software.
3. Repetir captura con token revocado y verificar rechazo.
4. Actualizar ficha y revisar historial.
5. Mover activo a bodega, asignar y desasignar.
6. Reasignar a otro empleado.
7. Descontinuar y dar de baja.
8. Consultar "Mis activos" como usuario final y ver el software de su equipo asignado.
8.1. Escanear con "Scan a computer" un computador no registrado; confirmar un traslado desde otro usuario, disputarlo y resolverlo como admin; asignar el código de inventario y completar una ubicación pendiente (P-17).
9. Verificar costo con y sin `is_asset_cost_manager`.
10. Revisar auditoría y reportes/exportaciones.
11. Crear prendas serializadas, asignar, devolver y reponer.
12. Asignar vehículo y revisar vencimientos.
13. Crear proveedor A y B; recibir el mismo material de ambos; consumir y devolver.
14. Revisar alertas de stock mínimo y documentos por vencer.
15. Revisar pendientes de empleados inactivos, incluyendo fecha de baja inválida.
16. Firmar matriz y acta.

### Criterios de aceptación

- Todos los RF de prioridad Alta en `Cumple`, o `Parcial` con plan de cierre aprobado.
- Sin defectos críticos que impidan registrar, asignar o desasignar.
- Costo oculto en todas las vistas y exportaciones para perfiles sin `is_asset_cost_manager`.
- Uniformes operan como unidades serializadas, sin stock por cantidad.
- Consumibles permiten múltiples proveedores para el mismo material.
- No existe dependencia de jerarquía de localizaciones.
- Reportes de pendientes toleran `termination_date` vacío o inválido.
- Auditoría suficiente para reconstruir historial de asignación y estado.
- Matriz y acta firmadas por el cliente.

## 9. Evidencias

- Capturas de pantalla por RF.
- Resultados de tests automatizados.
- PDF/Excel de ejemplo.
- Logs de auditoría.
- Matriz de validación completada.
- Acta de aceptación.

## 10. Criterios de entrada y salida de F5

### Entrada

- F1–F4 cerradas.
- Migraciones aplicadas en staging.
- Datos de prueba cargados.
- Tests automatizados verdes.
- Manual breve de uso por rol.

### Salida

- UAT ejecutada.
- Defectos críticos cerrados.
- Observaciones `Parcial` con plan y responsable.
- Aprobación del cliente.
- Plan de despliegue y rollback validado.
