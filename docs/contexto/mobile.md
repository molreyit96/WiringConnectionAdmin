# Módulo `mobile`: daily móvil, aprobación y timesheets

> Generado a partir del código de la rama feature/asset-inventory (commit 909a582), 2026-12-16. El código prevalece si hay diferencias.

## Propósito

Es la versión móvil, para cuadrillas, del reporte diario de producción. El técnico crea un `DailyMob` por día, cuadrilla y Location. Le asigna una orden de trabajo, empleados con horas, ítems de producción y documentos, y lo envía a aprobación. Un supervisor o manager lo aprueba o lo rechaza. Al aprobarlo, el sistema copia el daily al `Daily` web de `workOrder`, genera un PDF y lo envía por correo a los empleados. El módulo también trae un flujo de `Timesheet` individual más antiguo y un trigger de PostgreSQL que audita los cambios de estado.

- Rutas montadas en `/mobile/`: [app/app/urls.py:213](../../app/app/urls.py#L213). Rutas propias: [app/mobile/urls.py:7](../../app/mobile/urls.py#L7).
- Lógica en vistas basadas en funciones, en [app/mobile/views.py](../../app/mobile/views.py). No hay capa de servicios.

## Pantallas

Columna "Roles": **S** = control en servidor; **V** = solo visual (enlace o botón oculto en el template o el menú). "Login" significa `@login_required(login_url='/home/')` sin más chequeos.

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/mobile/` | `mobile` [views.py:85](../../app/mobile/views.py#L85) | `mobile/landing.html` (error) o redirect a `home` | GET | Login. Necesita un `Employee` con `Location` y un periodo `status=1` ([views.py:91-97](../../app/mobile/views.py#L91)) |
| `/mobile/home/<LocID>` | `mobile_home` [views.py:115](../../app/mobile/views.py#L115) | `mobile/home.html` | GET | Login. **No valida** que `LocID` pertenezca al usuario |
| `/mobile/crew/<perID>/<dID>/<crewID>/<LocID>` | `crew` [views.py:329](../../app/mobile/views.py#L329) | `mobile/crew.html` | GET | Login. S: redirige si `LocID` no es la Location principal ni una de `employeeLocation` del usuario ([views.py:366-368](../../app/mobile/views.py#L366)). Solo lista dailies con `created_by = usuario` ([views.py:507-518](../../app/mobile/views.py#L507)) |
| `/mobile/update_supervisor/<perID>/<dID>/<crewID>/<LocID>` | `update_supervisor` [views.py:589](../../app/mobile/views.py#L589) | `mobile/update_supervisor.html` | GET, POST | Login + bloqueo por periodo cerrado |
| `/mobile/create_daily/<pID>/<dID>/<LocID>` | `create_daily` [views.py:653](../../app/mobile/views.py#L653) | redirect | GET (crea) | Login + bloqueo por periodo cerrado. V: botón visible solo si `AddCrew` ([crew.html:250](../../app/templates/mobile/crew.html#L250)) |
| `/mobile/delete_daily/<id>/<LocID>` | `delete_daily` [views.py:719](../../app/mobile/views.py#L719) | redirect | GET (borra) | Solo login. Sin bloqueo por periodo ni chequeo de dueño o estado |
| `/mobile/update_order_daily/<woID>/<dailyID>/<LocID>` | `update_order_daily` [views.py:763](../../app/mobile/views.py#L763) | redirect | GET (modifica) | Solo login. Sin bloqueo por periodo |
| `/mobile/orders_payroll/<dailyID>/<LocID>` | `orders_payroll` [views.py:1672](../../app/mobile/views.py#L1672) | `mobile/orders_payroll.html` | GET | Login |
| `/mobile/send_payroll/<id>/<LocID>` | `send_payroll` [views.py:1646](../../app/mobile/views.py#L1646) | redirect | GET (modifica) | Login + bloqueo por periodo cerrado + estado ∈ {1,5} (S). Sin chequeo de dueño |
| `/mobile/save_daily_comment/<daily_id>` | `save_daily_comment` [views.py:2287](../../app/mobile/views.py#L2287) | JSON | POST (`@require_POST`) | Login. Sin bloqueo por periodo ni chequeo de dueño o estado |
| `/mobile/create_daily_emp/<id>/<LocID>` | `create_daily_emp` [views.py:817](../../app/mobile/views.py#L817) | `mobile/create_daily_emp.html` | GET, POST | Login + bloqueo por periodo cerrado |
| `/mobile/update_daily_emp/<id>/<LocID>` | `update_daily_emp` [views.py:949](../../app/mobile/views.py#L949) | `mobile/update_daily_emp.html` | GET, POST | Login + bloqueo por periodo cerrado |
| `/mobile/delete_daily_emp/<id>/<LocID>` | `delete_daily_emp` [views.py:1074](../../app/mobile/views.py#L1074) | redirect | GET (borra) | Login + bloqueo por periodo cerrado |
| `/mobile/create_daily_item/<id>/<LocID>` | `create_daily_item` [views.py:1120](../../app/mobile/views.py#L1120) | `mobile/create_daily_item.html` | GET, POST | Login + bloqueo por periodo cerrado |
| `/mobile/update_daily_item/<id>/<LocID>` | `update_daily_item` [views.py:1252](../../app/mobile/views.py#L1252) | `mobile/update_daily_item.html` | GET, POST | Login + bloqueo por periodo cerrado |
| `/mobile/delete_daily_item/<id>/<LocID>` | `delete_daily_item` [views.py:1351](../../app/mobile/views.py#L1351) | redirect | GET (borra) | Login + bloqueo por periodo cerrado |
| `/mobile/create_daily_docs/<id>/<LocID>/<docType>` | `BulkUploadView` [views.py:1499](../../app/mobile/views.py#L1499) | `mobile/create_daily_doc.html` / JSON | GET, POST | **Sin login** (es una `View` sin mixin). Bloqueo por periodo cerrado en POST |
| `/mobile/create_daily_docs_compressed/<id>/<LocID>/<docType>` | `BulkUploadCompressedView` [views.py:1402](../../app/mobile/views.py#L1402) | `mobile/create_daily_doc_compressed.html` / JSON | GET, POST | **Sin login**. Bloqueo por periodo cerrado en POST |
| `/mobile/delete_daily_docs/<id>/<LocID>` | `delete_daily_docs` [views.py:1602](../../app/mobile/views.py#L1602) | redirect | GET (borra) | Login + bloqueo por periodo cerrado |
| `/mobile/supervisor_list/` | `supervisor_list` [views.py:1882](../../app/mobile/views.py#L1882) | `mobile/supervisor_list.html` | GET, POST (filtro / `send_draft_id`) | Login. El alcance de los datos depende del rol (ver Roles). S: solo `is_staff`/`is_superAdmin` pueden reenviar borradores ([views.py:1912-1913](../../app/mobile/views.py#L1912)). V: menú "Payroll Approve" ([sidebar.html:160-165](../../app/templates/partials/sidebar.html#L160)) |
| `/mobile/approve_timesheet/<id>` | `approve_timesheet` [views.py:2306](../../app/mobile/views.py#L2306) | `mobile/approve_timesheet.html` | GET, POST | Solo login + bloqueo por periodo cerrado. **Sin chequeo de rol ni de estado**. V: el enlace se muestra a quien no es superAdmin/staff cuando `Status==2` ([supervisor_list.html:204](../../app/templates/mobile/supervisor_list.html#L204)) |
| `/mobile/update_daily_pdf/<id>` y `/mobile/save-pdf/<id>` | `save_pdf_daily` [views.py:2603](../../app/mobile/views.py#L2603) | JSON | POST | Login + `@csrf_exempt` + bloqueo por periodo cerrado |
| `/mobile/reject_timesheet/<id>/<origen>` | `reject_timesheet` [views.py:2166](../../app/mobile/views.py#L2166) | `mobile/reject_timesheet.html` (modal htmx) | GET, POST | **Sin `@login_required`**. Bloqueo por periodo cerrado. V: botón "Reject" según rol y estado ([reject_timesheet.html:555-562](../../app/templates/mobile/reject_timesheet.html#L555)) |
| `/mobile/create_daily_emp_sup/<id>/<LocID>` | `create_daily_emp_sup` [views.py:892](../../app/mobile/views.py#L892) | `mobile/create_daily_emp_sup.html` | GET, POST | Login + bloqueo por periodo cerrado. Sin chequeo de rol |
| `/mobile/update_daily_emp_sup/<id>/<LocID>` | `update_daily_emp_sup` [views.py:1011](../../app/mobile/views.py#L1011) | `mobile/update_daily_emp_sup.html` | GET, POST | Ídem |
| `/mobile/delete_daily_emp_sup/<id>/<LocID>` | `delete_daily_emp_sup` [views.py:1096](../../app/mobile/views.py#L1096) | redirect | GET (borra) | Ídem |
| `/mobile/create_daily_item_sup/<id>/<LocID>` | `create_daily_item_sup` [views.py:1186](../../app/mobile/views.py#L1186) | `mobile/create_daily_item_sup.html` | GET, POST | Ídem |
| `/mobile/update_daily_item_sup/<id>/<LocID>` | `update_daily_item_sup` [views.py:1301](../../app/mobile/views.py#L1301) | `mobile/update_daily_item_sup.html` | GET, POST | Ídem |
| `/mobile/delete_daily_item_sup/<id>/<LocID>` | `delete_daily_item_sup` [views.py:1375](../../app/mobile/views.py#L1375) | redirect | GET (borra) | Ídem |
| `/mobile/create_daily_docs_sup/<id>/<LocID>/<docType>` | `BulkUploadViewSup` [views.py:1550](../../app/mobile/views.py#L1550) | `mobile/create_daily_doc_sup.html` / JSON | GET, POST | **Sin login** |
| `/mobile/delete_daily_docs_sup/<id>/<LocID>` | `delete_daily_docs_sup` [views.py:1623](../../app/mobile/views.py#L1623) | redirect | GET (borra) | **Sin `@login_required`**. Bloqueo por periodo cerrado |
| `/mobile/approved_dailies/` | `approved_dailies` [views.py:2901](../../app/mobile/views.py#L2901) | `mobile/approved_dailies.html` | GET, POST | Login. Alcance por rol ([views.py:3013-3016](../../app/mobile/views.py#L3013)). V: menú solo para admin/superAdmin/staff ([sidebar.html:166-170](../../app/templates/partials/sidebar.html#L166)) |
| `/mobile/employee_list/` | `employee_list` [views.py:1787](../../app/mobile/views.py#L1787) | `mobile/employee_list.html` | GET | **Sin `@login_required`**. Timesheets propios en estado 1/5 |
| `/mobile/employee_submitted_list/` | `employee_submitted_list` [views.py:1799](../../app/mobile/views.py#L1799) | `mobile/employee_submitted_list.html` | GET | Login. Timesheets propios en estado 2/3/4 |
| `/mobile/create/` (declarada dos veces: [urls.py:61](../../app/mobile/urls.py#L61), [urls.py:63](../../app/mobile/urls.py#L63)) | `create` [views.py:1813](../../app/mobile/views.py#L1813) | `mobile/timesheet.html` | GET, POST | Login |
| `/mobile/update/<id>` | `update` [views.py:1847](../../app/mobile/views.py#L1847) | `mobile/timesheet.html` | GET, POST | Login. Sin chequeo de dueño |
| `/mobile/create_by_supervisor/` | `createBySupervisor` [views.py:2092](../../app/mobile/views.py#L2092) | `mobile/supervisor_timesheet.html` | GET, POST | Login. Sin chequeo de rol |
| `/mobile/update_by_super/<id>` | `updateBySuper` [views.py:2133](../../app/mobile/views.py#L2133) | `mobile/supervisor_timesheet.html` | GET, POST | Login. Sin chequeo de rol |
| `/mobile/update_status/<id>/<status>` | `update_status` [views.py:2113](../../app/mobile/views.py#L2113) | redirect | GET (modifica) | Login. Sin chequeo de rol |
| `/mobile/report_list/` | `report_list` [views.py:2640](../../app/mobile/views.py#L2640) | `mobile/report_list.html` | GET, POST | Login. Sin chequeo de rol (lista los `Timesheet` de todos) |
| `/mobile/get_report_list/<...6 params>` | `get_report_list` [views.py:2737](../../app/mobile/views.py#L2737) | Excel (xlwt) | GET | Login. Sin chequeo de rol |

Templates sin vista que los renderice: `mobile/approve_timesheet_2.html` e `mobile/index.html` (este último sirve de base). `landing.html` solo se usa en `mobile` ([views.py:93](../../app/mobile/views.py#L93)).

## Modelos

| Modelo | Definición | Campos clave | Notas |
|---|---|---|---|
| `DailyMob` | [models.py:71](../../app/mobile/models.py#L71) | `crew`, `Location`, `Period`, `day`, `woID` (FK `workOrder`, null), `supervisor` (**CharField** con el `employeeID`), `Status` (`prodStatus_choice`), `split_paymet`, `own_vehicle`, `total_pay`, `pdfDaily`, banderas `daily_rtb`/`daily_rtb_pep`/`daily_wp`/`daily_cd`/`daily_nfs`/`daily_fd`/`daily_production`, `daily_comments` (técnico), `comments` (supervisor), `created_by`, `crew_by_user`, `send_date`, `approved_*`, `rejected_*`, `deleted_*` | `unique_together = (Period, Location, day, crew)` ([models.py:110](../../app/mobile/models.py#L110)) |
| `DailyMobEmployee` | [models.py:112](../../app/mobile/models.py#L112) | `DailyID`, `EmployeeID`, `per_to_pay`, horas (`start/end_time`, lunch, `regular_hours`, `ot_hour`, `double_time`), `rt_pay`/`ot_pay`/`dt_pay`, `is_own_vehicle`, `own_vehicle_pay`, `payout`, `emp_rate` (snapshot), `production`, `on_call`, `bonus` | `unique_together = (DailyID, EmployeeID)` ([models.py:144](../../app/mobile/models.py#L144)). Las horas son enteros HHMM |
| `DailyMobItem` | [models.py:146](../../app/mobile/models.py#L146) | `DailyID`, `itemID` (FK `itemPrice`), `quantity`, `price`, `total`, `emp_payout` | `unique_together = (DailyID, itemID)` ([models.py:168](../../app/mobile/models.py#L168)) |
| `DailyMobDocs` | [models.py:171](../../app/mobile/models.py#L171) | `DailyID`, `docType` (1 Maps, 2 Pictures, 3 Material Backup, [models.py:22](../../app/mobile/models.py#L22)), `document` (`upload_to="dailys"`) | Índices en `(DailyID, docType)` y `created_date` ([models.py:187-190](../../app/mobile/models.py#L187)) |
| `DailyMobStatusAudit` | [models.py:196](../../app/mobile/models.py#L196) | `dailymob_id` (BigInteger, no FK), `old_status`, `new_status`, `operation`, `changed_at`, `db_user`, `session_user`, `app_user`, `txid`, `row_snapshot` | Lo llena solo el trigger. `row_snapshot` nunca se escribe (el trigger no lo incluye, [0020:8-14](../../app/mobile/migrations/0020_dailymobstatusaudit_trigger.py#L8)) |
| `Timesheet` | [models.py:35](../../app/mobile/models.py#L35) | `EmployeeID`, `date`, horas, millaje, `Status`, `Location`, `Period`, `crew` (FK a `workOrder.Daily`) | `unique_together = (EmployeeID, date)` ([models.py:67](../../app/mobile/models.py#L67)). Flujo legado (ver Sin confirmar) |

Catálogos de estado ([models.py:12-32](../../app/mobile/models.py#L12)): `prodStatus_choice` 1 Draft, 2 Sent, 3 Pending, 4 Approved, 5 Rejected, 6 Deleted; `dailyStatus_choice` (campo `daily_Status`) 1 Work in Progress, 2 Done.

Todos los modelos están registrados en el admin de Django ([admin.py:34-39](../../app/mobile/admin.py#L34)).

## Roles con acceso

Los roles son banderas de `workOrder.models.Employee` (detalle en [workorder-catalogos.md](workorder-catalogos.md)). `mobile` **no usa** `is_read_only`: no aparece en `views.py` ni en `templates/mobile/`.

- **Cualquier usuario autenticado con `Employee`**: entra a todo el flujo de crew (crear, editar y enviar dailies). Las vistas de mutación no comprueban que el usuario sea el `created_by` del daily. Los usuarios sin `Employee` provocan `AttributeError` en `mobile_home` y `crew` (`emp.Location`, [views.py:148](../../app/mobile/views.py#L148), [views.py:359](../../app/mobile/views.py#L359)). La consecuencia, un error 500, está sin confirmar.
- **`is_staff` / `is_superAdmin`**: en `supervisor_list` ven todos los dailies del periodo activo en estados 1, 2, 3 y 6 ([views.py:2050-2051](../../app/mobile/views.py#L2050)). Solo ellos pueden reenviar borradores (S, [views.py:1912](../../app/mobile/views.py#L1912)). En la UI no ven el botón de aprobar en `Status==2`: solo ven la lupa ([supervisor_list.html:190-193](../../app/templates/mobile/supervisor_list.html#L190)). En `Status==6` ven "Reject" (V, [reject_timesheet.html:555-562](../../app/templates/mobile/reject_timesheet.html#L555)). En `crew.html` pueden editar fuera del periodo activo (V, p. ej. [crew.html:249](../../app/templates/mobile/crew.html#L249)).
- **`is_manager`**: en `supervisor_list` ve los estados 2 y 3 de sus Locations, la principal más las de `employeeLocation` ([views.py:2052-2053](../../app/mobile/views.py#L2052)). Si filtra por una `location` concreta, la vista no comprueba que esté en su lista ([views.py:1991](../../app/mobile/views.py#L1991), [views.py:1994](../../app/mobile/views.py#L1994)).
- **Resto (supervisor u otro)**: rama `else` sin chequeo de `is_supervisor`. Ve los dailies con `supervisor = su employeeID` en estados 2 y 3 ([views.py:2054-2055](../../app/mobile/views.py#L2054)). El filtro con estado + location + empleado omite la restricción por supervisor ([views.py:2025](../../app/mobile/views.py#L2025)).
- **`is_admin`**: solo cambia el alcance en `approved_dailies`, junto con staff/superAdmin ([views.py:2943](../../app/mobile/views.py#L2943), [views.py:3013](../../app/mobile/views.py#L3013)).
- **Aprobar y rechazar**: el control es **solo visual**. `approve_timesheet` solo exige login; `reject_timesheet` ni siquiera eso.

## Reglas de negocio

### Estados de `DailyMob`

```
           create_daily                    send_payroll (Status ∈ {1,5})
 (nuevo) ───────────────► 1 Draft ─────────────────────────────────────► 2 Sent
                            │  supervisor_list send_draft_id                 │
                            │  (staff/superAdmin, woID+supervisor+empleados) │
                            └───────────────────────────────────────────────►│
                                                                             │ approve_timesheet
            5 Rejected ◄──── reject_timesheet (sin validar estado) ──────────┤
               │                                                             ▼
               └──── send_payroll ──► 2 Sent                            4 Approved ──► crea workOrder.Daily
                                                                             │
                          workOrder.delete_daily (borrado del Daily web) ──► 6 Deleted
 3 Pending: definido pero ninguna vista de mobile lo asigna (sin confirmar si se usa)
```

1. **Creación**: el número de `crew` es el último de (Period, Location, day) + 1, y `crew_by_user` es el último del usuario + 1. Se calcula sin bloqueo ([views.py:683-703](../../app/mobile/views.py#L683)). El daily nace en `Status=1` (default, [models.py:82](../../app/mobile/models.py#L82)).
2. **Días editables**: en `home` el botón solo está activo para hoy y ayer. Los lunes también se habilita el viernes de la semana 1 ([views.py:243-262](../../app/mobile/views.py#L243)). En `crew`, `AddCrew` solo vale True para hoy y ayer, o para el viernes anterior si hoy es lunes (≤3 días) ([views.py:507-518](../../app/mobile/views.py#L507)). Los dailies rechazados se pueden editar siempre (V, [crew.html:303-304](../../app/templates/mobile/crew.html#L303)).
3. **Periodo fuera de rango**: si hoy o ayer cae fuera del periodo activo, se usa el periodo `periodID=-1` ([views.py:177-190](../../app/mobile/views.py#L177)). Al crear un periodo, `workOrder.create_period` reasigna los `DailyMob` del periodo -1 que caen en sus fechas ([workOrder/views.py:4496-4502](../../app/workOrder/views.py#L4496)).
4. **Periodo cerrado (`status == 3`)**: `_closed_period_guard` responde 403 y audita en `logInAudit` con `operationType="Blocked-ClosedPeriod"` ([views.py:49-81](../../app/mobile/views.py#L49)). Se aplica en create/update/delete de emp e ítems, docs, `send_payroll`, `approve`, `reject`, `update_supervisor` y `save_pdf_daily`. **No** se aplica en `delete_daily`, `update_order_daily` ni `save_daily_comment`. `update_ptp_Emp` tampoco recalcula si el periodo está cerrado ([views.py:1701](../../app/mobile/views.py#L1701)). Hay un test en [workOrder/tests_emp_rate.py:562](../../app/workOrder/tests_emp_rate.py#L562) y otro en [tests.py:235](../../app/mobile/tests.py#L235).
5. **Envío (`send_payroll`)**: solo pasa de 1 o 5 a 2 y fija `send_date`. Cualquier otro estado se ignora ([views.py:1655-1662](../../app/mobile/views.py#L1655)). Los tests [tests.py:38](../../app/mobile/tests.py#L38), [tests.py:50](../../app/mobile/tests.py#L50), [tests.py:56](../../app/mobile/tests.py#L56) y [tests.py:62](../../app/mobile/tests.py#L62) lo cubren.
6. **Reenvío de borradores** desde `supervisor_list`: exige `is_staff`/`is_superAdmin` (si no, 403) y periodo no cerrado. El daily debe estar en `Status==1`, tener `woID`, tener `supervisor` distinto de vacío y de `"0"` y tener al menos un empleado. Si no cumple, no cambia nada y redirige ([views.py:1910-1931](../../app/mobile/views.py#L1910)). No exige ítems: la UI solo muestra un `alert` ([supervisor_list.html:224](../../app/templates/mobile/supervisor_list.html#L224)). Tests: [tests.py:178](../../app/mobile/tests.py#L178), [tests.py:196](../../app/mobile/tests.py#L196), [tests.py:206](../../app/mobile/tests.py#L206) y [tests.py:216](../../app/mobile/tests.py#L216).
7. **Empleados del daily**: se excluyen los supervisores y los empleados ya cargados en dailies del mismo día, Location y `woID` ([views.py:826-837](../../app/mobile/views.py#L826)). El horario del primer empleado se usa como valor inicial ([views.py:840-848](../../app/mobile/views.py#L840)). El empleado debe tener una tarifa válida (`resolve_employee_rate`, ver [utils.md](utils.md)). Si no la tiene, se muestra un error en el form ([views.py:866-875](../../app/mobile/views.py#L866)).
8. **Snapshot `emp_rate`**: se guarda al crear la fila. Al editar solo se refresca si cambia el empleado o si el snapshot es nulo o ≤0 ([views.py:985-989](../../app/mobile/views.py#L985)). Tests: [workOrder/tests_emp_rate.py:335](../../app/workOrder/tests_emp_rate.py#L335) y [workOrder/tests_emp_rate.py:375](../../app/workOrder/tests_emp_rate.py#L375).
9. **Cálculo de horas** (`calculate_hours`): ≤8 h son regulares; de 8 a 12 h son 8 regulares + OT; más de 12 h son 8 regulares + 4 OT + doble tiempo ([views.py:3106-3117](../../app/mobile/views.py#L3106)).
10. **Pago por empleado** (`update_ptp_Emp`, [views.py:1697](../../app/mobile/views.py#L1697)):
    - Con `split_paymet`, `per_to_pay = 100 / nº empleados` ([views.py:1711](../../app/mobile/views.py#L1711)).
    - Con ítems, `payout = Σ(item.total) × per_to_pay / 100`, más un 5 % de la producción si `is_own_vehicle` ([views.py:1753-1760](../../app/mobile/views.py#L1753)).
    - Sin ítems, el pago es por horas: RT × tarifa, OT × 1.5 y DT × 2 ([views.py:1762-1766](../../app/mobile/views.py#L1762)).
    - Se suman `on_call` y `bonus`. Si el snapshot es ≤0, se usa la tarifa resuelta y se persiste ([views.py:1747-1751](../../app/mobile/views.py#L1747)).
    - El "own vehicle" por crew está desactivado (código comentado, [views.py:1727-1730](../../app/mobile/views.py#L1727)).
    - `DailyMob.total_pay` guarda la **suma redondeada de `per_to_pay`**, no el pago en dinero ([views.py:1782](../../app/mobile/views.py#L1782)).
11. **Ítems**: solo se ofrecen los `itemPrice` de la Location del daily con `item__is_new=True` que aún no están en el daily ([views.py:1144](../../app/mobile/views.py#L1144)). `total = quantity × emp_payout` (el pago al empleado, no el precio de venta) ([views.py:1169](../../app/mobile/views.py#L1169)).
12. **Asignar orden** (`orders_payroll` → `update_order_daily`):
    - Se listan las órdenes en `Status` 1 o 2 que no pertenecen a otra Location. Desde el 08/09/2026 se permite repetir la misma orden el mismo día ([views.py:1679-1682](../../app/mobile/views.py#L1679)).
    - Al asignar, la orden anterior vuelve a `Status=1` y se limpian `Location`, `UserName` y `WCSup` ([views.py:779-790](../../app/mobile/views.py#L779)).
    - La nueva orden pasa a `Status=2` y toma la Location, el usuario y el supervisor del daily ([views.py:797-806](../../app/mobile/views.py#L797)).
    - En `crew`, `woCount` avisa si la orden ya está en otro daily del mismo día ([views.py:532](../../app/mobile/views.py#L532)).
13. **Supervisor**: `update_supervisor` guarda el `employeeID` en `DailyMob.supervisor` y lo copia a `workOrder.WCSup` ([views.py:616-639](../../app/mobile/views.py#L616)).
14. **Borrar un daily** (`delete_daily`): es un borrado **físico** (`obj.delete()`, [views.py:734](../../app/mobile/views.py#L734)), no el estado 6. Si no quedan dailies de esa orden, la orden vuelve a `Status=1` y se limpian sus datos ([views.py:749-757](../../app/mobile/views.py#L749)).
15. **Aprobación** (`approve_timesheet`, dentro de `@transaction.atomic`):
    - **Tarifas**: si no hay ítems y algún empleado no tiene tarifa resoluble, la aprobación se aborta con un mensaje ([views.py:2364-2384](../../app/mobile/views.py#L2364)).
    - **Daily ya existente**: si ya hay un `Daily` con `mobile_id`, solo se marca 4 y se redirige ([views.py:2390-2407](../../app/mobile/views.py#L2390)).
    - **Recálculo y PDF**: se recalcula `update_ptp_Emp` y se genera el PDF del lado servidor con `html_to_pdf_save`. Esta función ignora el HTML recibido y construye su propio HTML ([views.py:2409-2417](../../app/mobile/views.py#L2409), [views.py:3128](../../app/mobile/views.py#L3128)).
    - **Copia a `workOrder`**: crea `workOrder.Daily` con `mobile_id`, `sent_by` y comentarios ([views.py:2437-2456](../../app/mobile/views.py#L2437)). Copia los empleados a `DailyEmployee`, con snapshot `emp_rate` y `Status=1`, los ítems a `DailyItem` y los documentos a `DailyDocs` ([views.py:2460-2526](../../app/mobile/views.py#L2460)). Después pone `Status=4` y los campos `approved_*` ([views.py:2530-2533](../../app/mobile/views.py#L2530)).
    - **Ready to Bill**: `daily_rtb` pasa la orden a `'7'` y `daily_rtb_pep` a `'8'` ([views.py:2536-2545](../../app/mobile/views.py#L2536)).
    - **Correo**: se envía el PDF a cada empleado vía Brevo ([views.py:2548-2570](../../app/mobile/views.py#L2548)).
16. **Rechazo**: pone `Status=5` y los campos `rejected_*`, y avisa por correo a los empleados ([views.py:2205-2234](../../app/mobile/views.py#L2205)). En `home`, los rechazados del usuario se cuentan y se listan ([views.py:133-135](../../app/mobile/views.py#L133)).
17. **Borrado desde la web**: al borrar el `Daily` web en `workOrder.delete_daily`, el `DailyMob` asociado pasa a `Status=6` y guarda `deleted_*` ([workOrder/views.py:7789-7797](../../app/workOrder/views.py#L7789)).
18. **Auditoría de estado en BD**:
    - **Trigger**: `trg_dailymob_status_audit` corre `AFTER INSERT OR UPDATE OF "Status" OR DELETE`. En UPDATE solo registra si el estado cambia (`IS DISTINCT FROM`). Guarda `current_user`, `session_user`, `current_setting('app.current_user', true)` (vacío → NULL) y `txid_current()` ([0020:4-40](../../app/mobile/migrations/0020_dailymobstatusaudit_trigger.py#L4)).
    - **Middleware**: `SetCurrentUserMiddleware`, registrado justo después de `AuthenticationMiddleware` ([settings.py:66-67](../../app/app/settings.py#L66)), ejecuta `set_config('app.current_user', username, false)` (a nivel de sesión) antes de la vista y lo vacía en `finally` ([middleware.py:17-36](../../app/app/middleware.py#L17)). Los errores se ignoran en silencio ([middleware.py:20-21](../../app/app/middleware.py#L20)).
    - **Tests**: [tests.py:98](../../app/mobile/tests.py#L98) cubre la app con usuario, [tests.py:118](../../app/mobile/tests.py#L118) el ORM directo (`app_user` NULL) y [tests.py:178](../../app/mobile/tests.py#L178) el reenvío, que queda registrado con `app_user='admin'`.
19. **Timesheet (legado)**: al editarlo, los estados 2 a 4 bloquean el form (`TimesheetDisabledForm`, [views.py:1853-1856](../../app/mobile/views.py#L1853)). El nuevo estado llega del cliente en `newstatus` ([views.py:1824-1825](../../app/mobile/views.py#L1824)).

## Conexión con otros módulos

- **workOrder: órdenes** ([workorder-ordenes.md](workorder-ordenes.md)):
  - `DailyMob.woID` es FK a `workOrder` ([models.py:76](../../app/mobile/models.py#L76)).
  - mobile cambia `Status`, `Location`, `UserName`, `WCSup` y `UploadDate` de la orden (reglas 12-15).
  - `workOrder.order` marca la orden como usada si hay `DailyMob` ([workOrder/views.py:1130-1134](../../app/workOrder/views.py#L1130)).
  - `updateLinkOrder` mueve los `DailyMob` de la orden manual a la orden real ([workOrder/views.py:1681-1688](../../app/workOrder/views.py#L1681)).
- **workOrder: producción diaria** ([workorder-produccion-diaria.md](workorder-produccion-diaria.md)):
  - La aprobación crea `Daily`, `DailyEmployee`, `DailyItem` y `DailyDocs`.
  - `Daily.mobile_id` es un `IntegerField` sin FK ([workOrder/models.py:329](../../app/workOrder/models.py#L329)).
  - `workOrder.payroll` muestra `mobileInfo` ([workOrder/views.py:5121-5123](../../app/workOrder/views.py#L5121)).
  - `record_daily_pdf_download` regenera el PDF con `mobile_views.html_to_pdf_save` ([workOrder/views.py:5791-5795](../../app/workOrder/views.py#L5791)).
  - El borrado web marca el daily móvil como 6 (regla 17).
- **workOrder: payroll** ([workorder-payroll.md](workorder-payroll.md)):
  - Usa los periodos `workOrder.period` (activo `status=1`, cerrado `status=3`, comodín `periodID=-1`).
  - El snapshot `emp_rate` se copia al `DailyEmployee`.
  - Tests cruzados: [workOrder/tests_emp_rate.py:238](../../app/workOrder/tests_emp_rate.py#L238) y [workOrder/tests_emp_rate_coverage.py:97](../../app/workOrder/tests_emp_rate_coverage.py#L97).
- **workOrder: facturación** ([workorder-facturacion.md](workorder-facturacion.md)): los estados de orden `'7'` y `'8'` se fijan al aprobar. Los campos `estimate`/`invoice` se copian vacíos.
- **workOrder: catálogos** ([workorder-catalogos.md](workorder-catalogos.md)): `Employee` (roles, `Location`, `employeeLocation`), `Locations`, `itemPrice`/`item.is_new` y `authorizedBilling`. `update_item` impide borrar `itemPrice` usados en `DailyMobItem` ([workOrder/views.py:1830-1831](../../app/workOrder/views.py#L1830)).
- **utils** ([utils.md](utils.md)): `resolve_employee_rate` y `send_email_via_brevo_with_attachment` ([views.py:24-25](../../app/mobile/views.py#L24)).
- **authentication** ([authentication.md](authentication.md)): `login_url='/home/'` en todos los decoradores.
- **assets** ([assets.md](assets.md)): sin relación.

## Riesgos

1. **Vistas sin autenticación**:
   - `reject_timesheet` ([views.py:2166](../../app/mobile/views.py#L2166)) permite rechazar cualquier daily y enviar correos.
   - `delete_daily_docs_sup` ([views.py:1623](../../app/mobile/views.py#L1623)) borra documentos.
   - `BulkUploadView`, `BulkUploadCompressedView` y `BulkUploadViewSup` ([views.py:1402](../../app/mobile/views.py#L1402), [views.py:1499](../../app/mobile/views.py#L1499), [views.py:1550](../../app/mobile/views.py#L1550)) aceptan subidas de archivos.
   - `employee_list` ([views.py:1787](../../app/mobile/views.py#L1787)) tampoco exige login.

   La protección CSRF de los POST sigue activa por middleware.
2. **Aprobación sin control de rol ni estado**: cualquier usuario autenticado puede aprobar cualquier daily por URL, incluidos borradores o rechazados ([views.py:2304-2320](../../app/mobile/views.py#L2304)). Aprobar crea producción y payroll en `workOrder` y puede pasar la orden a Ready to Bill. Los `*_sup` (editar empleados e ítems de dailies ajenos) tampoco comprueban el rol ([views.py:892](../../app/mobile/views.py#L892)).
3. **Mutaciones por GET y sin dueño (IDOR)**:
   - `delete_daily`, `delete_daily_emp`/`item`/`docs`, `send_payroll`, `update_order_daily`, `create_daily` y `update_status` cambian datos con GET. El template los llama con `window.location.href` ([crew.html:1049](../../app/templates/mobile/crew.html#L1049)).
   - Ninguna comprueba `created_by` ni la Location del usuario.
   - `delete_daily` además ignora el bloqueo por periodo cerrado y el estado: se puede borrar físicamente un daily ya aprobado, dejando huérfano el `Daily.mobile_id` ([views.py:719-734](../../app/mobile/views.py#L719)).
   - `update_status` permite poner cualquier estado en cualquier `Timesheet` ([views.py:2113-2123](../../app/mobile/views.py#L2113)).
4. **Doble aprobación / integridad**:
   - La comprobación `exists_in_daily` no usa `select_for_update`, y `Daily.mobile_id` no es único ([views.py:2390](../../app/mobile/views.py#L2390), [workOrder/models.py:329](../../app/workOrder/models.py#L329)). Dos POST concurrentes pueden crear dos `Daily`.
   - El número de crew del `Daily` nuevo se calcula con el periodo activo `per` pero se crea con `obj.Period` ([views.py:2430](../../app/mobile/views.py#L2430), [views.py:2440](../../app/mobile/views.py#L2440)). Puede chocar con `unique_together` de `Daily` ([workOrder/models.py:346](../../app/workOrder/models.py#L346)) y revertir la aprobación.
   - `create_daily` tiene la misma carrera sobre `crew` ([views.py:683-703](../../app/mobile/views.py#L683)).
5. **Correo dentro de la transacción**: los correos de aprobación se envían dentro de `@transaction.atomic` ([views.py:2305](../../app/mobile/views.py#L2305), [views.py:2566](../../app/mobile/views.py#L2566)). Si algo falla después, el correo ya salió aunque la BD se revierta. Además, `except Exception: raise` es un bloque sin efecto ([views.py:2583-2584](../../app/mobile/views.py#L2583)).
6. **Orden reseteada sin validar**: `update_order_daily` y `delete_daily` devuelven la orden anterior a `Status=1` aunque tenga otros dailies, o una orden repetida desde el 08/09/2026, o un estado avanzado ([views.py:779-790](../../app/mobile/views.py#L779), [views.py:749-757](../../app/mobile/views.py#L749)).
7. **Fuga de datos por rol**:
   - `report_list`/`get_report_list` exportan los `Timesheet` de todas las Locations a cualquier usuario autenticado ([views.py:2640](../../app/mobile/views.py#L2640), [views.py:2737](../../app/mobile/views.py#L2737)).
   - El manager y la rama `else` de `supervisor_list` saltan el alcance al filtrar por location ([views.py:1991](../../app/mobile/views.py#L1991), [views.py:2025](../../app/mobile/views.py#L2025)).
   - `mobile_home` no valida `LocID` ([views.py:120](../../app/mobile/views.py#L120)).
8. **Bugs probables**:
   - En `Timesheet`, `total_hours = calculate_hours(...)` asigna una tupla de 4 valores a un `FloatField` ([views.py:1834](../../app/mobile/views.py#L1834), [views.py:1863](../../app/mobile/views.py#L1863), [views.py:2102](../../app/mobile/views.py#L2102), [views.py:2150](../../app/mobile/views.py#L2150)).
   - `update_status` renderiza `"mobile/timesheet.html/<id>"`, un template inexistente ([views.py:2130](../../app/mobile/views.py#L2130)).
   - En `approved_dailies`, `emp` se compara con `""` y podría reemplazarse por `"0"` ([views.py:2940-2941](../../app/mobile/views.py#L2940)).
   - `LocID == 0` compara un str con un int y nunca es True ([views.py:155](../../app/mobile/views.py#L155)).
   - En la semana 2 de `home`, la regla "si hoy es viernes, habilitar el miércoles" contradice el comentario del lunes ([views.py:305-313](../../app/mobile/views.py#L305)).
   - Los turnos que cruzan medianoche dan horas negativas ([views.py:3078](../../app/mobile/views.py#L3078), [views.py:3106](../../app/mobile/views.py#L3106)).
   - `update_daily_item` calcula `price`/`total` antes de reasignar `itemID` desde POST ([views.py:1274-1284](../../app/mobile/views.py#L1274)).
9. **Escritura en GET**: `mobile_home`, sin periodo activo, reescribe en cada visita las fechas (`fromDate`, `toDate`, `payDate`) del periodo comodín `periodID=-1` ([views.py:122-131](../../app/mobile/views.py#L122)). Si ese periodo no existe, falla con `AttributeError`.
10. **Rendimiento**: `mobile_home` y `crew` hacen consultas N+1 por día y por daily para sumar cantidades ([views.py:219-224](../../app/mobile/views.py#L219), [views.py:446-450](../../app/mobile/views.py#L446)). `update_ptp_Emp` vuelve a consultar cada fila de empleado ([views.py:1715](../../app/mobile/views.py#L1715), [views.py:1742](../../app/mobile/views.py#L1742)). El middleware hace 2 consultas extra por request autenticado ([middleware.py:28-36](../../app/app/middleware.py#L28)).
11. **Auditoría evadible / incompleta**: si `set_config` falla, el error se ignora y `app_user` queda NULL sin aviso ([middleware.py:20-21](../../app/app/middleware.py#L20)). `row_snapshot` nunca se llena. Los cambios a ítems y empleados no se auditan.
12. **HTML sin escapar** en el PDF y el correo: `daily_comments` y otros campos se interpolan directamente en el HTML ([views.py:3244](../../app/mobile/views.py#L3244)). `save_pdf_daily` es `@csrf_exempt` y sobrescribe el `pdfDaily` de cualquier daily ([views.py:2602-2625](../../app/mobile/views.py#L2602)).

## Sin confirmar

- Si el estado 3 (Pending) de `DailyMob` se asigna en algún sitio. No se encontró ninguna asignación en `mobile/` ni en `workOrder/views.py` para `DailyMob` (quizá se haga con SQL en `scripts/`).
- El significado de `period.status == 2`. En el código solo se ve 1 = activo y 3 = cerrado, y `status` no tiene choices ([workOrder/models.py:280](../../app/workOrder/models.py#L280)).
- Si el flujo `Timesheet` (`create`, `update`, `employee_list`, `report_list`, `createBySupervisor`) sigue en uso. No hay ningún enlace en el menú lateral. Solo se llega a él desde templates de `mobile`.
- Si `DailyMobApprovedForm` y `DailyMobRejectedForm` fallan al validar dailies de un periodo que no tiene `status=1`, porque el campo `Period` deshabilitado usa `queryset=period.objects.filter(status=1)` ([forms.py:288](../../app/mobile/forms.py#L288), [forms.py:319](../../app/mobile/forms.py#L319)).
- Si `reject_timesheet.html` guarda los comentarios del supervisor. `render_field form.comments ... name="crew"` renombra el input ([reject_timesheet.html:537](../../app/templates/mobile/reject_timesheet.html#L537)), así que `comments` podría llegar vacío.
- El efecto exacto de los usuarios sin `Employee` (500 esperado por `AttributeError`).
- Si `approved_dailies` falla en POST por la reasignación `emp = "0"` (solo si `emp` es None o `""`).
- Si hay más consumidores de `DailyMob` fuera de `mobile/` y `workOrder/views.py`, como los scripts SQL en `scripts/` (no revisados).
