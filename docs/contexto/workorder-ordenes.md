# workOrder: órdenes de trabajo

> Generado a partir del código de la rama feature/asset-inventory (commit 909a582), 2026-12-16. El código prevalece si hay diferencias.

## Propósito

Ciclo de vida de una orden de trabajo (WO): importación desde Excel, detección de duplicados, creación manual de órdenes temporales (`E-n`), listado y filtrado según el rol, edición, cambios de estado con bitácora (`woStatusLog`), comentarios (`woCommentLog`), enlace de una orden manual con la orden real importada, eliminación lógica (copia a `DeletedWorkOrders`) y restauración, y exportación del listado a Excel. Todas las rutas están en [app/app/urls.py](../../app/app/urls.py#L11) (workOrder no tiene `urls.py`). Las vistas son funciones en [app/workOrder/views.py](../../app/workOrder/views.py).

## Pantallas

"Roles" indica quién ve el enlace en la interfaz. **Ninguna vista de este flujo revisa el rol en el servidor.** Todas, salvo `get_wo_comment_log`, solo exigen `@login_required`. Lo que cambia según el rol es el queryset que devuelven las vistas de listado.

| URL | Vista | Template | Método(s) | Roles (enlace visible / control en servidor) |
|---|---|---|---|---|
| `/upload/` ([urls:13](../../app/app/urls.py#L13)) | `simple_upload` ([views:64](../../app/workOrder/views.py#L64)) | `upload.html` | GET, POST (archivo `myfile`, solo `.xlsx`) | Menú: superAdmin, admin, staff ([sidebar.html:39](../../app/templates/partials/sidebar.html#L39)). Servidor: cualquier usuario autenticado |
| `/order_list/` ([urls:18](../../app/app/urls.py#L18)) | `listOrders` ([views:436](../../app/workOrder/views.py#L436)) | `order_list.html` | GET, POST (filtros) | Menú: superAdmin, admin, staff ([sidebar.html:32](../../app/templates/partials/sidebar.html#L32)). El queryset depende del rol (ver Reglas) |
| `/order_list_sup/` ([urls:21](../../app/app/urls.py#L21)) | `order_list_sup` ([views:777](../../app/workOrder/views.py#L777)) | `order_list_sup.html` | GET, POST | Menú: solo supervisor ([sidebar.html:49](../../app/templates/partials/sidebar.html#L49)). La vista también atiende a managers ([views:861](../../app/workOrder/views.py#L861)) |
| `/order_list_location/<userID>` ([urls:20](../../app/app/urls.py#L20)) | `order_list_location` ([views:764](../../app/workOrder/views.py#L764)) | `order_list_location.html` | GET | Sin enlace activo: solo aparece comentado en `navbar_menu.html:41`. Toma el usuario de la URL, no de la sesión |
| `/order_detail/<id>/<isSupervisor>` ([urls:19](../../app/app/urls.py#L19)) | `order_detail` ([views:10007](../../app/workOrder/views.py#L10007)) | `order_detail.html` | GET | Desde los listados. Los botones Edit y Link se ocultan cuando `Status == "5"`, salvo para superAdmin o staff, y también cuando `isSupervisor` no es `"False"` ([order_detail.html:143](../../app/templates/order_detail.html#L143)). Solo es visual |
| `/order/<orderID>` ([urls:23](../../app/app/urls.py#L23)) | `order` ([views:1038](../../app/workOrder/views.py#L1038)) | `order.html` | GET, POST | Cualquier usuario autenticado. superAdmin y staff reciben `workOrderFormAdmin`, que permite editar `prismID`, `workOrderId` y `PO`; los demás reciben `workOrderForm` ([views:1046](../../app/workOrder/views.py#L1046)) |
| `/create_order/` ([urls:22](../../app/app/urls.py#L22)) | `create_order` ([views:1474](../../app/workOrder/views.py#L1474)) | `order.html` | GET, POST | Botón visible para superAdmin, staff y admin ([order_list.html:147](../../app/templates/order_list.html#L147)). Servidor: cualquier usuario |
| `/order_supervisor/<orderID>` ([urls:25](../../app/app/urls.py#L25)) | `order_supervisor` ([views:1320](../../app/workOrder/views.py#L1320)) | `order_supervisor.html` | GET, POST | No se encontraron enlaces a esta URL en los templates. Servidor: cualquier usuario, cualquier orden |
| `/delete_order/<id>` ([urls:24](../../app/app/urls.py#L24)) | `delete_order` ([views:1162](../../app/workOrder/views.py#L1162)) | redirección a `/order_list/` | GET | Botón para staff y superAdmin ([order.html:43](../../app/templates/order.html#L43)). El bloqueo por "en uso" se hace solo en JS ([order.html:10](../../app/templates/order.html#L10)) |
| `/deleted_order_list/` ([urls:26](../../app/app/urls.py#L26)) | `DeletedlistOrders` ([views:422](../../app/workOrder/views.py#L422)) | `deleted_order_list.html` | GET | Menú: superAdmin, admin, staff ([sidebar.html:35](../../app/templates/partials/sidebar.html#L35)). Lista todas las eliminadas sin filtrar por localización |
| `/deleted_order_detail/<id>` ([urls:27](../../app/app/urls.py#L27)) | `deleted_order_detail` ([views:10028](../../app/workOrder/views.py#L10028)) | `deleted_order_detail.html` | GET, POST | Cualquier usuario autenticado |
| `/restore_delete_order/<id>` ([urls:28](../../app/app/urls.py#L28)) | `restore_delete_order` ([views:1221](../../app/workOrder/views.py#L1221)) | redirección a `/deleted_order_list/` | GET | Botón para staff y superAdmin ([deleted_order_detail.html:36](../../app/templates/deleted_order_detail.html#L36)). Servidor: cualquier usuario |
| `/duplicate_order_list/` ([urls:36](../../app/app/urls.py#L36)) | `duplicatelistOrders` ([views:1010](../../app/workOrder/views.py#L1010)) | `duplicate_order_list.html` | GET | Menú: superAdmin, admin, staff ([sidebar.html:44](../../app/templates/partials/sidebar.html#L44)) |
| `/checkOrder/<pID>` ([urls:37](../../app/app/urls.py#L37)) | `checkOrder` ([views:1023](../../app/workOrder/views.py#L1023)) | `checkOrder.html` | GET | Desde el listado de duplicados |
| `/insertDupOrder/<dupID>` ([urls:34](../../app/app/urls.py#L34)) | `insertDupOrder` ([views:1416](../../app/workOrder/views.py#L1416)) | `landing.html` | GET | Botón Insert ([checkOrder.html:127](../../app/templates/checkOrder.html#L127)) |
| `/updateDupOrder/<pID>/<dupID>` ([urls:33](../../app/app/urls.py#L33)) | `updateDupOrder` ([views:1339](../../app/workOrder/views.py#L1339)) | `landing.html` | GET | Botón Update ([checkOrder.html:128](../../app/templates/checkOrder.html#L128)) |
| `/deleteDupOrder/<pID>` ([urls:35](../../app/app/urls.py#L35)) | `deleteDupOrder` ([views:1461](../../app/workOrder/views.py#L1461)) | `landing.html` | GET | Botón Discard ([checkOrder.html:129](../../app/templates/checkOrder.html#L129)) |
| `/link_order_list/<id>` ([urls:44](../../app/app/urls.py#L44)) | `linkOrderList` ([views:1630](../../app/workOrder/views.py#L1630)) | `link_order_list.html` | GET | Botón Link Order: solo para órdenes importadas que aún no están enlazadas ([order_detail.html:147](../../app/templates/order_detail.html#L147)) |
| `/link_order/<id>/<manualid>` ([urls:45](../../app/app/urls.py#L45)) | `linkOrder` ([views:1642](../../app/workOrder/views.py#L1642)) | `link_order.html` | GET | Confirmación del enlace |
| `/updateLinkOrder/<id>/<manualid>` ([urls:46](../../app/app/urls.py#L46)) | `updateLinkOrder` ([views:1654](../../app/workOrder/views.py#L1654)) | `landing.html` | GET | Ejecuta el enlace ([link_order.html:125](../../app/templates/link_order.html#L125)) |
| `/list_linked_orders/` ([urls:190](../../app/app/urls.py#L190)) | `list_linked_orders` ([views:11593](../../app/workOrder/views.py#L11593)) | `order_list.html` (staff) / `order_linked_list.html` (resto) | GET, POST | Ruta del bloque "Temp URL's". Solo los usuarios staff reciben resultados |
| `/update_linked_orders/` ([urls:182](../../app/app/urls.py#L182)) | `update_linked_orders` ([views:11536](../../app/workOrder/views.py#L11536)) | `landing.html` | GET | Mantenimiento temporal. Cualquier usuario autenticado puede ejecutarlo |
| `/status_log/<id>/<isSupervisor>` ([urls:111](../../app/app/urls.py#L111)) | `status_log` ([views:7840](../../app/workOrder/views.py#L7840)) | `order_status_log.html` | GET | Todos (botón siempre habilitado) |
| `/wo_comment_log/<woID>/<isSupervisor>` ([urls:178](../../app/app/urls.py#L178)) | `wo_comment_log` ([views:11278](../../app/workOrder/views.py#L11278)) | `wo_comment_log.html` (modal htmx) | GET, POST | Botón Add Comment ([order_detail.html:103](../../app/templates/order_detail.html#L103)) |
| `/get_wo_comment_log/<id>` ([urls:179](../../app/app/urls.py#L179)) | `get_wo_comment_log` ([views:11298](../../app/workOrder/views.py#L11298)) | `get_wo_comment_log.html` | GET | **Sin `@login_required`** |
| `/get_order_list/<estatus>/<loc>/<pid>/<addR>/<invNumber>/<invAmount>/<invAmountF>/<superV>` ([urls:117](../../app/app/urls.py#L117)) | `get_order_list` ([views:6971](../../app/workOrder/views.py#L6971)) | Excel `orders.xls` (xlwt) | GET | Botón Download ([order_list.html:146](../../app/templates/order_list.html#L146), [order_list_sup.html:124](../../app/templates/order_list_sup.html#L124)) |
| `/upload_invoice/<int:order_id>/` ([urls:17](../../app/app/urls.py#L17)) | `upload_invoice` ([views:10061](../../app/workOrder/views.py#L10061)) | `upload_invoice.html` (**no existe**) | POST (el GET falla) | Modal en `order_detail.html` ([order_detail.html:197](../../app/templates/order_detail.html#L197)) |
| `/truncateData/` ([urls:32](../../app/app/urls.py#L32)) | `truncateData` ([views:1000](../../app/workOrder/views.py#L1000)) | `HttpResponse` | GET | Sin enlace. **Borra todas las órdenes** (ver Riesgos) |

Total: 28 rutas.

## Modelos

| Modelo | Definición | Campos clave | Notas |
|---|---|---|---|
| `workOrder` | [models.py:92](../../app/workOrder/models.py#L92) | `prismID`, `workOrderId`, `PO`, `POAmount` (texto), `Status` (código texto, `status_choice`), `WCSup` → Employee, `Location` → Locations, `uploaded`, `linkedOrder`, `UploadDate` (texto), `invoiceFile`, `created_date`, `createdBy` | `unique_together = (prismID, workOrderId, PO)` ([models.py:123](../../app/workOrder/models.py#L123)). Montos y fechas se guardan como `CharField` |
| `DeletedWorkOrders` | [models.py:128](../../app/workOrder/models.py#L128) | Los mismos campos que `workOrder`, más `deleted_date` y `deletedBy` | Copia plana de la orden eliminada. No conserva sus registros relacionados |
| `workOrderDuplicate` | [models.py:166](../../app/workOrder/models.py#L166) | Las 19 columnas del Excel, todas en texto (`WCSup` y `Status` también) | **No tiene `Location`**. `unique_together = (prismID, workOrderId, PO, POAmount)` |
| `woStatusLog` | [models.py:483](../../app/workOrder/models.py#L483) | `woID` (CASCADE), `currentStatus`, `nextStatus`, `created_date`, `createdBy` | Bitácora de cambios de estado, escrita a mano en cada vista |
| `woCommentLog` | [models.py:494](../../app/workOrder/models.py#L494) | `woID` (CASCADE), `comment`, `created_date`, `createdBy` | Comentarios del usuario y entradas `[SYSTEM]` que escribe el enlace de órdenes |
| `status_choice` | [models.py:12](../../app/workOrder/models.py#L12) | `'1'` Not Started, `'2'` Work in Progress, `'3'` Pending Docs, `'4'` Pending Revised WO, `'5'` Invoiced, `'6'` Transferred, `'7'` Ready to Bill, `'8'` RTB / Pending External Production | Tupla de choices, no es un modelo |

Formularios: `workOrderForm` ([forms.py:71](../../app/workOrder/forms.py#L71)) deshabilita `prismID`, `workOrderId`, `PO`, `created_date` y `createdBy` ([forms.py:124](../../app/workOrder/forms.py#L124)). `workOrderFormAdmin` ([forms.py:190](../../app/workOrder/forms.py#L190)) deja editables los tres identificadores. `DeletedworkOrderForm` ([forms.py:131](../../app/workOrder/forms.py#L131)). `woCommentLogForm` ([forms.py:853](../../app/workOrder/forms.py#L853)). En los tres formularios de orden, el combo `WCSup` solo ofrece supervisores activos con usuario ([forms.py:91](../../app/workOrder/forms.py#L91)).

## Roles con acceso

Los roles se leen de `Employee` por `user__username` en cada vista. Todo el control de rol en este flujo se limita a dos cosas:

1. **Filtrado del listado** (en el servidor, solo para lectura):
   - `listOrders`: superAdmin ve todo. Sin filtros, recibe una lista vacía (`id = -1`) ([views:583](../../app/workOrder/views.py#L583)).
   - admin: queda limitado a `emp.Location` más sus `employeeLocation` ([views:604](../../app/workOrder/views.py#L604)), con las excepciones descritas en Riesgos.
   - staff sin flags: ve las órdenes creadas desde el 2025-03-03 ([views:722](../../app/workOrder/views.py#L722)).
   - `order_list_sup`: manager ve sus localizaciones ([views:861](../../app/workOrder/views.py#L861)). Supervisor ve solo las órdenes con `WCSup` igual a él ([views:927](../../app/workOrder/views.py#L927)). Cualquier otro ve `WCSup = 0` ([views:984](../../app/workOrder/views.py#L984)).
2. **Control visual**: el menú lateral ([sidebar.html:32-51](../../app/templates/partials/sidebar.html#L32)), los botones Delete y Restore (solo superAdmin y staff) y el botón Edit, que se oculta cuando la orden está Invoiced.
   - `is_read_only` se aplica solo en el cliente: CSS y [readonly-controls.js](../../app/static/js/readonly-controls.js#L84), cargados desde [index.html:125](../../app/templates/index.html#L125). El servidor acepta los POST de un usuario de solo lectura.
   - `is_asset_cost_manager` no interviene en este flujo.
   - `is_manager` no aparece en `listOrders`. Un manager que no es staff cae en la rama final, que no llena `context["orders"]` ([views:741-756](../../app/workOrder/views.py#L741)).

## Reglas de negocio

- **Importación por Excel**:
  - Solo se acepta `.xlsx` ([views:83](../../app/workOrder/views.py#L83)). Las columnas se leen por posición (0 a 18).
  - Si ya existe una orden con el mismo `prismID`, la fila va a `workOrderDuplicate` ([views:93](../../app/workOrder/views.py#L93)). Solo se compara `prismID`, no la clave única completa.
  - Las órdenes nuevas entran con `Status='1'` y `uploaded=True` ([views:136](../../app/workOrder/views.py#L136)), y se registra `woStatusLog` con `nextStatus=1` ([views:146](../../app/workOrder/views.py#L146)).
  - Las columnas `Status` y `WCSup` del Excel se ignoran en las órdenes nuevas.
  - Si el insert falla, la fila también va a duplicados ([views:156](../../app/workOrder/views.py#L156)).
- **Orden manual o temporal**: `create_order` genera `E-<n>` con la secuencia `django-sequences` `"wo"` y lo asigna a `prismID`, `workOrderId` y `PO` ([views:1483-1489](../../app/workOrder/views.py#L1483)). Crea la orden con `Status=1` y `uploaded=False` (valor por defecto), y registra `woStatusLog` ([views:1495](../../app/workOrder/views.py#L1495)).
- **Cambio de estado manual** (`/order/<id>`):
  - Si `Status` cambia, se escribe `woStatusLog(currentStatus, nextStatus)` y se reinicia `UploadDate` ([views:1141-1150](../../app/workOrder/views.py#L1141)).
  - No hay una máquina de estados. El `if obj.Status != '5'` ([views:1062](../../app/workOrder/views.py#L1062)) solo reordena las mismas 8 opciones, así que se puede pasar de cualquier estado a cualquier otro.
- **"Días" en el listado**: `date_difference` calcula días desde `UploadDate` para los estados 2, 3, 4, 6, 7 y 8 ([views:11432](../../app/workOrder/views.py#L11432)). Como `UploadDate` se reinicia en cada cambio de estado, en la práctica mide los días en el estado actual.
- **Ocultar órdenes manuales ya enlazadas**: todos los listados aplican `.exclude(linkedOrder__isnull=False, uploaded=False)` (por ejemplo, [views:545](../../app/workOrder/views.py#L545)).
- **Enlace de una orden manual con la real** (`updateLinkOrder`, atómico, [views:1653](../../app/workOrder/views.py#L1653)):
  - Marca la orden real con `linkedOrder="updated"` y la manual con `linkedOrder=<id real>` ([views:1661-1665](../../app/workOrder/views.py#L1661)).
  - Copia `Status` y `Location` de la manual a la real sin escribir `woStatusLog` ([views:1668](../../app/workOrder/views.py#L1668)).
  - Mueve `Daily`, `DailyMob`, `internalPO`, `externalProduction`, `authorizedBilling`, `woEstimate` y `woInvoice` a la orden real, y deja un `woCommentLog` `[SYSTEM]` en ambas órdenes ([views:1741](../../app/workOrder/views.py#L1741)).
  - No mueve `woAdjustment`, `payroll.woId`, `woStatusLog` ni `woCommentLog` previos.
  - Si ocurre un error, hace rollback explícito ([views:1757](../../app/workOrder/views.py#L1757)).
- **Duplicados**:
  - `insertDupOrder` crea una orden nueva con `Status '1'` y borra el duplicado ([views:1416](../../app/workOrder/views.py#L1416)).
  - `updateDupOrder` sobrescribe los datos de la orden existente si su estado está en `['2','3','4','5','7','8']` ([views:1349](../../app/workOrder/views.py#L1349)). En los demás casos intenta recrearla con el mismo `id` y `Status '1'`.
  - `deleteDupOrder` descarta el duplicado.
- **Eliminación** (`delete_order`): copia la orden a `DeletedWorkOrders` con `deletedBy` ([views:1172-1203](../../app/workOrder/views.py#L1172)), borra su `woStatusLog` y luego la orden ([views:1209-1211](../../app/workOrder/views.py#L1209)).
  - La validación "en uso" (payroll, Daily, DailyMob, billing, PO, estimate, invoice, adjustment, comentarios) se calcula en `order` ([views:1069-1131](../../app/workOrder/views.py#L1069)), pero solo se aplica en JS.
- **Restauración**: recrea la orden desde `DeletedWorkOrders` con un `id` nuevo y borra la copia ([views:1231-1265](../../app/workOrder/views.py#L1231)). No restaura el historial ni los datos relacionados.
- **Comentarios**: `wo_comment_log` guarda `createdBy` y `created_date` ([views:11289](../../app/workOrder/views.py#L11289)). Se listan ordenados por fecha ([views:11309](../../app/workOrder/views.py#L11309)).
- **Exportación Excel** (`get_order_list`): genera 21 columnas ([views:6996](../../app/workOrder/views.py#L6996)).
  - Con `superV="False"` usa `get_list_orders`; si no, `get_list_orders_bySupervisor` ([views:7002-7005](../../app/workOrder/views.py#L7002)).
  - Payroll se calcula solo con `DailyEmployee.payout` de las Daily web ([views:7015](../../app/workOrder/views.py#L7015)).
  - Billing usa `materialize_authorized_billing` y `calculate_billing_amount` ([views:7090](../../app/workOrder/views.py#L7090)).
  - Balance = `POAmount` − payroll − PO interna − producción externa ([views:7053](../../app/workOrder/views.py#L7053)).
- **Factura adjunta**: `upload_invoice` guarda el PDF en `workOrder.invoiceFile` (`upload_to="InvoiceWO"`) ([views:10066](../../app/workOrder/views.py#L10066)).
- **Cambios de estado desde otros flujos** (solo referencia):
  - Asignar una Daily pone la orden en `2`, y la anterior vuelve a `1` con log ([views:4559-4590](../../app/workOrder/views.py#L4559)).
  - `update_daily_status` pone `7` u `8` sin log ([views:4907](../../app/workOrder/views.py#L4907)).
  - Estimate y partial pasan a `4` o `5` ([views:2910-2964](../../app/workOrder/views.py#L2910)), e invoice a `5` ([views:3319](../../app/workOrder/views.py#L3319)).
  - `upload_payroll` pone `2` sin log ([views:402](../../app/workOrder/views.py#L402)).
  - Mobile cambia el estado sin `woStatusLog` ([mobile/views.py:751](../../app/mobile/views.py#L751), [mobile/views.py:797](../../app/mobile/views.py#L797)).

## Conexión con otros módulos

- [workorder-produccion-diaria.md](workorder-produccion-diaria.md): `Daily` y `externalProduction` apuntan a la orden con CASCADE ([models.py:318](../../app/workOrder/models.py#L318), [models.py:598](../../app/workOrder/models.py#L598)). Asignar una Daily cambia el `Status`, el `Location` y el `WCSup` de la orden.
- [workorder-payroll.md](workorder-payroll.md): `payroll.woId` usa SET_NULL ([models.py:251](../../app/workOrder/models.py#L251)). `upload_payroll` asigna localización y supervisor y pone la orden en `2`.
- [workorder-facturacion.md](workorder-facturacion.md): `authorizedBilling`, `internalPO`, `woEstimate`, `woInvoice` y `woAdjustment` usan CASCADE ([models.py:290](../../app/workOrder/models.py#L290), [536](../../app/workOrder/models.py#L536), [632](../../app/workOrder/models.py#L632), [650](../../app/workOrder/models.py#L650), [682](../../app/workOrder/models.py#L682)). La exportación del listado usa sus cálculos. Desde el detalle se abren `/billing_list/`, `/po_list/` y `/payroll_detail/`.
- [workorder-catalogos.md](workorder-catalogos.md): `Locations`, `Employee` (`WCSup`, flags de rol) y `employeeLocation` definen el alcance del listado. `logInAuditLog` registra el acceso a las pantallas ([views:4798](../../app/workOrder/views.py#L4798)).
- [mobile.md](mobile.md): `DailyMob.woID` usa CASCADE ([mobile/models.py:76](../../app/mobile/models.py#L76)). El enlace de órdenes mueve `DailyMob`.
- [assets.md](assets.md): los lotes y movimientos de consumibles referencian `workOrder` como `project`, con SET_NULL ([assets/models.py:600](../../app/assets/models.py#L600), [assets/models.py:670](../../app/assets/models.py#L670)).
- [authentication.md](authentication.md): `login_url='/home/'` en todos los decoradores.

## Riesgos

1. **`/truncateData/` borra todas las órdenes, duplicados y payroll** con un simple GET de cualquier usuario autenticado ([views:1000-1006](../../app/workOrder/views.py#L1000), [urls:32](../../app/app/urls.py#L32)).
2. **Eliminación sin control en el servidor y por GET**:
   - `delete_order` no valida rol ni "en uso" ([views:1162](../../app/workOrder/views.py#L1162)).
   - Al borrar la orden, el CASCADE elimina `Daily`, `DailyMob`, `authorizedBilling`, `internalPO`, `woEstimate`, `woInvoice`, `woAdjustment` y los logs (ver los FKs en Conexión).
   - `restore_delete_order` no recupera nada de eso. Un enlace precargado (CSRF por GET) basta para destruir datos.
3. **Sin autorización por rol ni por localización en las mutaciones**: `order`, `create_order`, `order_supervisor`, `updateLinkOrder`, `insertDupOrder`, `updateDupOrder`, `deleteDupOrder`, `restore_delete_order`, `update_linked_orders` y `simple_upload` aceptan a cualquier usuario autenticado con cualquier `id`.
   - Todas, salvo los POST de `order` y `create_order`, son GET que cambian estado.
   - `is_read_only` solo se aplica en JS ([readonly-controls.js:84](../../app/static/js/readonly-controls.js#L84)).
4. **`get_wo_comment_log` sin `@login_required`** ([views:11298](../../app/workOrder/views.py#L11298)): expone comentarios de cualquier orden. `request.user` anónimo no rompe el filtro (sin confirmar si se renderiza completo).
5. **Fuga de localización para admin y manager**:
   - Con estado y localización a la vez, admin filtra por el `loc` del POST sin comprobar que sea suya ([views:654](../../app/workOrder/views.py#L654)). Lo mismo pasa en la exportación ([views:6869](../../app/workOrder/views.py#L6869)) y para manager ([views:910](../../app/workOrder/views.py#L910)).
   - Con `estatus == "1"`, admin ve las órdenes Not Started de todas las localizaciones, porque el `exclude` combina tres condiciones con AND ([views:662-663](../../app/workOrder/views.py#L662)). El comentario del código sugiere que es intencional; sin confirmar.
6. **Bug de filtro por rango de monto** (superAdmin y admin): usa `total__lte = invAmount` en lugar de `invAmountF` ([views:563](../../app/workOrder/views.py#L563), [631](../../app/workOrder/views.py#L631), [6787](../../app/workOrder/views.py#L6787), [6847](../../app/workOrder/views.py#L6847)).
7. **`listOrders` no devuelve órdenes en la rama final** (usuario sin flags de admin y que no es staff, incluido manager): calcula `orders` pero no lo asigna a `context` ([views:741-756](../../app/workOrder/views.py#L741)). Si además `emp.Location` es `None`, las líneas [452](../../app/workOrder/views.py#L452), [604](../../app/workOrder/views.py#L604) y [791](../../app/workOrder/views.py#L791) lanzan `AttributeError`.
8. **`updateDupOrder` falla siempre en la rama "recrear"**: lee `dupOrder.Location`, que no existe en `workOrderDuplicate` ([views:1392](../../app/workOrder/views.py#L1392), [models.py:166](../../app/workOrder/models.py#L166)). En la otra rama sobrescribe `prismID`, `PO` y `createdBy` de una orden con producción y facturación, sin log.
9. **`deleted_order_detail` busca en la tabla equivocada**: usa `workOrder.objects.filter(id=id)` con el id de `DeletedWorkOrders` ([views:10041](../../app/workOrder/views.py#L10041)). Si no hay coincidencia, falla con `None.Status`; si la hay, escribe el log en otra orden.
10. **Bitácora de estado incompleta**: no escriben `woStatusLog` el enlace de órdenes ([views:1668](../../app/workOrder/views.py#L1668)), `order_supervisor` ([views:1328](../../app/workOrder/views.py#L1328)), `update_daily_status` ([views:4907](../../app/workOrder/views.py#L4907)), `upload_payroll` ([views:402](../../app/workOrder/views.py#L402)) ni mobile ([mobile/views.py:797](../../app/mobile/views.py#L797)).
11. **El enlace de órdenes no mueve todo**: quedan en la orden manual `woAdjustment` y `payroll.woId` ([views:1654-1734](../../app/workOrder/views.py#L1654)). `update_linked_orders` no mueve `DailyMob`, billing, estimate ni invoice, y se reaplica a todas las órdenes enlazadas en cada ejecución ([views:11547](../../app/workOrder/views.py#L11547)).
12. **La exportación es lenta y escribe datos**:
    - Hace varias consultas por orden (N+1) ([views:7015-7090](../../app/workOrder/views.py#L7015)).
    - Llama a `materialize_authorized_billing` dentro de un GET, así que exportar modifica `authorizedBilling` ([views:7090](../../app/workOrder/views.py#L7090)).
    - El payroll del Excel ignora `DailyMob` ([views:7015](../../app/workOrder/views.py#L7015)).
13. **La detección de duplicados en la importación solo compara `prismID`** ([views:93](../../app/workOrder/views.py#L93)), aunque la clave única es `(prismID, workOrderId, PO)`. Los errores se tragan en silencio en los contadores.
14. **`upload_invoice` con GET falla**: el template `upload_invoice.html` no existe en el repositorio. No valida que el archivo sea PDF ni el rol del usuario ([views:10061-10076](../../app/workOrder/views.py#L10061)).
15. **`order` asume que existe `Employee`**: un usuario sin `Employee` produce `AttributeError` en `emp.is_superAdmin` ([views:1046](../../app/workOrder/views.py#L1046)).
16. **Enlaces rotos en templates**:
    - `order_linked_list.html` arma `/get_order_list/` con 3 segmentos en lugar de 8 ([order_linked_list.html:90](../../app/templates/order_linked_list.html#L90)).
    - `deleted_order_list.html` reutiliza el botón Download de las órdenes activas ([deleted_order_list.html:146](../../app/templates/deleted_order_list.html#L146)).
17. **Sin restricción de transición de estado**: cualquier editor puede regresar una orden Invoiced (`5`) a otro estado ([views:1062](../../app/workOrder/views.py#L1062)). El botón Edit solo se oculta en la interfaz.

## Sin confirmar

- El orden real de columnas del Excel de importación. Se infiere de los índices `data[0..18]`; no hay plantilla en el repositorio.
- Si `/order_supervisor/` y `/order_list_location/` siguen en uso. No se encontraron enlaces activos.
- Si mostrar a admin las órdenes Not Started de todas las localizaciones es intencional ([views:660-663](../../app/workOrder/views.py#L660)).
- Si `get_wo_comment_log` se renderiza completo para un usuario anónimo, porque `index.html` usa `emp` y `user`.
- Si `restore_delete_order` deja la transacción en estado inválido cuando el `IntegrityError` se captura dentro de `@transaction.atomic` ([views:1220](../../app/workOrder/views.py#L1220)), por ejemplo si la orden se reimportó.
- Si `materialize_authorized_billing`, llamado desde la exportación, puede alterar datos facturados. Se detalla en [workorder-facturacion.md](workorder-facturacion.md).
- El comportamiento exacto de `DailyMob` y de sus hijos al borrar la orden, más allá del CASCADE directo.
