# Contexto del sistema Wiring Connection Admin

> Generado a partir del código de la rama `feature/asset-inventory` (commit 909a582), 2026-12-16. El código prevalece si hay diferencias.

Esta carpeta explica, módulo por módulo, cómo funciona el sistema según el código real. Es el punto de partida para entender una pantalla, una regla de negocio o el impacto de un cambio.

## Cómo usar esta carpeta

- Empieza por la tabla de abajo y abre el archivo del módulo que vas a tocar.
- Las afirmaciones van con su cita `archivo:línea`, enlazada al código.
- Lo que no se pudo verificar en el código está marcado **(sin confirmar)** y se repite al final de cada archivo, en la sección "Sin confirmar".
- Si un cambio altera una pantalla, una regla o un permiso, actualiza el archivo correspondiente en el mismo cambio.
- Los números de línea envejecen con cada edición. Si una cita ya no coincide, busca el nombre de la función.

Todos los archivos siguen la misma estructura: Propósito, Pantallas, Modelos, Roles con acceso, Reglas de negocio, Conexión con otros módulos, Riesgos y Sin confirmar.

## Índice

| Archivo | Módulo / flujo | Qué cubre |
|---|---|---|
| [workorder-ordenes.md](workorder-ordenes.md) | workOrder · Órdenes | Importación, listados, detalle, edición, estados (`woStatusLog`), comentarios, órdenes enlazadas y duplicadas, borrado y restauración, Excel de órdenes |
| [workorder-produccion-diaria.md](workorder-produccion-diaria.md) | workOrder · Producción diaria | `Daily` y sus empleados, ítems y documentos; PDF del daily; banderas de estado; producción externa |
| [workorder-payroll.md](workorder-payroll.md) | workOrder · Payroll | Periodos, payroll y detalle, aprobación, cierre y reapertura, payout, snapshot de `emp_rate`, recaps por correo, comando `fix_emp_rate` |
| [workorder-facturacion.md](workorder-facturacion.md) | workOrder · Facturación | Producción autorizada, `billing_list`, estimates, invoices y ajustes, direcciones de facturación, PO internas |
| [workorder-catalogos.md](workorder-catalogos.md) | workOrder · Catálogos | Ítems y precios, localizaciones, empleados, vendors y subcontratistas, auditoría de login, admin e import-export. **Contiene el modelo de roles de todo el sistema** |
| [mobile.md](mobile.md) | mobile | `DailyMob` y su ciclo de estados, aprobación y rechazo por supervisor, timesheets, payroll móvil, trigger de auditoría de estado |
| [authentication.md](authentication.md) | authentication + núcleo | Login, logout, home por rol, recuperación y cambio de contraseña, menú lateral, configuración de `settings.py` y despliegue |
| [assets.md](assets.md) | assets | Inventario de activos completo: categorías, bodegas, activos, asignaciones, uniformes, vehículos, proveedores, consumibles, captura por agente, auditoría y diferencias con el diseño F0/F5 |
| [utils.md](utils.md) | utils | Tarifas (`resolve_employee_rate`), envío de correo con Brevo, filtros de plantilla |

## Cómo se conectan los módulos

```
Catálogos (Locations, Employee, item/itemPrice, vendor, subcontractor)
        │
        ▼
Órdenes (workOrder) ──────────────► Facturación (authorizedBilling → woEstimate → woInvoice)
        │                                     ▲
        ├─► Producción diaria web (Daily) ────┤
        │                                     │
        └─► Producción móvil (DailyMob) ──aprobación──► crea Daily web
                                              │
                         Payroll (period, payroll) ◄── emp_rate snapshot en DailyEmployee
Assets: usa Employee, Locations y workOrder (proyecto de consumibles); no afecta payroll ni facturación.
```

- La producción de una orden puede estar en **dos tablas**: `Daily` (web) y `DailyMob` (móvil). Al aprobar un `DailyMob` se crea el `Daily` web correspondiente. Ver [mobile.md](mobile.md) y [workorder-produccion-diaria.md](workorder-produccion-diaria.md).
- Payroll guarda la tarifa del empleado como snapshot (`emp_rate`). Facturación usa **solo** ese snapshot: si falta, registra un error y factura 0, sin respaldo con la tarifa vigente ([app/workOrder/views.py:4704-4718](../../app/workOrder/views.py#L4704-L4718), test [app/workOrder/tests_emp_rate.py:792](../../app/workOrder/tests_emp_rate.py#L792)).
- Los roles son flags booleanos en `Employee`. Ver la sección "Modelo de roles del sistema" en [workorder-catalogos.md](workorder-catalogos.md).

## Hallazgo transversal: control de acceso

En las apps legacy (`workOrder`, `mobile`) casi todas las vistas solo exigen `@login_required`. Los roles, el modo solo lectura (`is_read_only`) y el bloqueo por periodo cerrado se aplican sobre todo en el menú, los templates o JavaScript, no en el servidor. Muchas acciones que modifican datos aceptan GET. `assets` es la excepción: valida los permisos en el servidor ([app/assets/permissions.py](../../app/assets/permissions.py)).

## Riesgos prioritarios

Seleccionados de los 9 archivos. Los marcados **verificado** se revisaron directamente en el código al consolidar este índice; el resto viene de los informes de cada archivo.

| # | Riesgo | Dónde | Detalle |
|---|---|---|---|
| 1 | `/truncateData/` borra todas las órdenes, duplicados y payroll con un GET de cualquier usuario autenticado (**verificado**) | [app/workOrder/views.py:999-1007](../../app/workOrder/views.py#L999-L1007), ruta en [app/app/urls.py:32](../../app/app/urls.py#L32) | [workorder-ordenes.md](workorder-ordenes.md) |
| 2 | Escalada de privilegios: cualquier usuario autenticado puede editar un `Employee` y activarse `is_superAdmin` / `is_admin` (**verificado**) | [app/workOrder/views.py:1608-1620](../../app/workOrder/views.py#L1608-L1620), [app/workOrder/forms.py:44-65](../../app/workOrder/forms.py#L44-L65) | [workorder-catalogos.md](workorder-catalogos.md) |
| 3 | Vistas sin `@login_required` que modifican datos (**verificado**): estado de orden por daily, registro de descarga de PDF (además `csrf_exempt`), subida de documentos, recap de payroll, rechazo de daily móvil, restaurar PO interna, ajustes y comentarios de estimate | [views.py:4884](../../app/workOrder/views.py#L4884), [5779](../../app/workOrder/views.py#L5779), [5674](../../app/workOrder/views.py#L5674), [5815](../../app/workOrder/views.py#L5815), [1273](../../app/workOrder/views.py#L1273), [11903](../../app/workOrder/views.py#L11903), [11929](../../app/workOrder/views.py#L11929); [app/mobile/views.py:2166](../../app/mobile/views.py#L2166) | Varios archivos |
| 4 | La página de error del envío de recaps concatena `settings.EMAIL_HOST_PASSWORD` (**verificado**); hoy provoca un 500 porque la variable no está definida en settings | [app/workOrder/views.py:6632](../../app/workOrder/views.py#L6632) | [utils.md](utils.md), [workorder-payroll.md](workorder-payroll.md) |
| 5 | El cambio de contraseña no pide la actual ni aplica los validadores de Django (**verificado**) | [app/authentication/views.py:332-340](../../app/authentication/views.py#L332-L340) | [authentication.md](authentication.md) |
| 6 | Producción solo por HTTP, sin cookies seguras ni HSTS; login sin límite de intentos | Ver citas en el archivo | [authentication.md](authentication.md) |
| 7 | Periodos de payroll: cualquier usuario autenticado puede aprobar, cerrar o reabrir; `delete_daily` y el POST de `/payroll/` ignoran el periodo cerrado | Ver citas en los archivos | [workorder-payroll.md](workorder-payroll.md), [workorder-produccion-diaria.md](workorder-produccion-diaria.md) |
| 8 | Borrados en cascada de producción e historial vía GET (`delete_item`, `delete_order`, `delete_daily` móvil) | Ver citas en los archivos | [workorder-catalogos.md](workorder-catalogos.md), [workorder-ordenes.md](workorder-ordenes.md), [mobile.md](mobile.md) |
| 9 | Aprobación móvil sin chequeo de rol ni de estado, y sin bloqueo de fila: puede duplicar el `Daily` web | Ver citas en el archivo | [mobile.md](mobile.md) |
| 10 | Facturación: montos de invoice calculados distinto en BD y en PDF; filas contadas a la vez como facturadas y pendientes; cambios por GET sin transacción | Ver citas en el archivo | [workorder-facturacion.md](workorder-facturacion.md) |
| 11 | Captura de assets: un token puede escribir en cualquier computador (no valida la asignación); los registros `denied` se pierden en el rollback de algunas transacciones | Ver citas en el archivo | [assets.md](assets.md) |

## Puntos sin confirmar

Cada archivo termina con su sección "Sin confirmar". Los temas que se repiten entre archivos y conviene aclarar con negocio u operación:

- Significado de `period.status` (1 abierto, 2 aprobado, 3 cerrado: deducido del código; el modelo no define choices).
- Si hay TLS delante del nginx de producción.
- Qué rutas siguen en uso: utilidades "Temp URL", `/order_supervisor/`, `/order_list_location/`, `/update_daily/`, flujo de `Timesheet`.
- Si `readonly-controls.js` se carga en todas las pantallas que dependen de `is_read_only`.
- Si existe y está desplegado el agente Windows de captura de activos (no está en este repositorio).
