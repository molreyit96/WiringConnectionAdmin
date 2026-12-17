# workOrder: payroll web (periodos, cierre, recaps y emp_rate)

> Generado a partir del código de la rama feature/asset-inventory (commit 909a582), 2026-12-16. El código prevalece si hay diferencias.

## Propósito

Gestiona el pago a cuadrillas en la parte web de `workOrder`:

- Ciclo de vida del periodo de pago (`period`): abierto (1), aprobado por supervisor (2) y cerrado (3). Al cerrar se crea el siguiente periodo.
- Pantalla de payroll por día, cuadrilla y location, que recalcula el pago de cada empleado (`update_ptp_Emp`).
- Snapshot de tarifa por fila (`DailyEmployee.emp_rate`) resuelto con `utils.rates.resolve_employee_rate`, y bloqueo de cambios en periodos cerrados.
- Recaps PDF por empleado (`employeeRecap`) y su envío por correo vía Brevo.
- Exportaciones Excel (resumen del periodo y reporte por empleado).
- Carga histórica de payroll desde Excel (`payroll`, `payrollDetail`), utilidades de recálculo masivo y el comando `fix_emp_rate`.

La captura de `Daily`, `DailyEmployee` y `DailyItem` está en [workorder-produccion-diaria.md](workorder-produccion-diaria.md).

## Pantallas

Ninguna ruta de este flujo valida los flags de rol de `Employee` en servidor. "login" indica que solo existe `@login_required`. La columna Roles separa lo que hace el servidor de lo que solo oculta el template.

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/upload_payroll/` ([app/app/urls.py:14](../../app/app/urls.py#L14)) | `upload_payroll` [app/workOrder/views.py:185](../../app/workOrder/views.py#L185) | `upload_payroll.html` | GET, POST (xlsx) | Servidor: login. El enlace del menú está comentado ([app/templates/partials/navbar_menu.html:8](../../app/templates/partials/navbar_menu.html#L8)). |
| `/period_list/` ([app/app/urls.py:76](../../app/app/urls.py#L76)) | `period_list` [app/workOrder/views.py:4258](../../app/workOrder/views.py#L4258) | `period_list.html` | GET | Servidor: login. Visual: menú Catalog > Periods solo para superAdmin/admin/staff ([app/templates/partials/sidebar.html:124](../../app/templates/partials/sidebar.html#L124), [app/templates/partials/sidebar.html:128](../../app/templates/partials/sidebar.html#L128)). |
| `/location_period_list/<id>` ([app/app/urls.py:77](../../app/app/urls.py#L77)) | `location_period_list` [app/workOrder/views.py:4276](../../app/workOrder/views.py#L4276) | `location_period_list.html` | GET | Servidor: login y filtro por location (staff/superAdmin ven todas; el resto ve `Employee.Location` más `employeeLocation`) [app/workOrder/views.py:4288](../../app/workOrder/views.py#L4288). Visual: botones Gen Recap, Send Recap, approve sup., Close Payroll y Open Period solo para superAdmin/staff ([app/templates/location_period_list.html:48](../../app/templates/location_period_list.html#L48)). |
| `/supervisor_approval/<id>` ([app/app/urls.py:112](../../app/app/urls.py#L112)) | `supervisor_appoval` [app/workOrder/views.py:7968](../../app/workOrder/views.py#L7968) | `sup_approval.html` | GET, POST | Servidor: login. Visual: botón solo con `period.status == 1` y superAdmin/staff ([app/templates/location_period_list.html:51](../../app/templates/location_period_list.html#L51)). |
| `/close_payroll/<id>` ([app/app/urls.py:114](../../app/app/urls.py#L114)) | `close_payroll` [app/workOrder/views.py:7992](../../app/workOrder/views.py#L7992) | `close_payroll.html` | GET, POST | Servidor: login. Visual: botón solo con `status == 2` y superAdmin/staff ([app/templates/location_period_list.html:53](../../app/templates/location_period_list.html#L53)). |
| `/open_period/<id>` ([app/app/urls.py:115](../../app/app/urls.py#L115)) | `open_period` [app/workOrder/views.py:8030](../../app/workOrder/views.py#L8030) | Ninguno (redirect) | GET (cambia estado) | Servidor: login. Visual: botón solo con `status == 3` y superAdmin/staff ([app/templates/location_period_list.html:55](../../app/templates/location_period_list.html#L55)). |
| `/payroll/<perID>/<dID>/<crewID>/<LocID>` ([app/app/urls.py:80](../../app/app/urls.py#L80)) | `payroll` [app/workOrder/views.py:5010](../../app/workOrder/views.py#L5010) | `payroll.html` | GET, POST | Servidor: login. Con `LocID > 0` no valida la location [app/workOrder/views.py:5035](../../app/workOrder/views.py#L5035). Visual: menú Payroll para manager/admin/superAdmin/supervisor/staff ([app/templates/partials/sidebar.html:159](../../app/templates/partials/sidebar.html#L159)). Los controles de edición se muestran si superAdmin/staff o `period.status == 1` ([app/templates/payroll.html:707](../../app/templates/payroll.html#L707), [app/templates/payroll.html:737](../../app/templates/payroll.html#L737)). |
| `/payroll_audit/<id>` ([app/app/urls.py:81](../../app/app/urls.py#L81)) | `payroll_audit` [app/workOrder/views.py:7859](../../app/workOrder/views.py#L7859) | `payroll_audit.html` | GET | Servidor: login. Muestra `DailyAudit` de un Daily. |
| `/payroll_audit_delete/<perID>/<LocID>/<dID>` ([app/app/urls.py:82](../../app/app/urls.py#L82)) | `payroll_audit_delete` [app/workOrder/views.py:7945](../../app/workOrder/views.py#L7945) | `payroll_audit.html` | GET | Servidor: login, sin validar la location. Muestra `payrollAudit` (dailies borrados). |
| `/recap/<perID>` ([app/app/urls.py:104](../../app/app/urls.py#L104)) | `recap` [app/workOrder/views.py:5815](../../app/workOrder/views.py#L5815) | `recap_template.html` (PDF) y redirect | GET | Servidor: **ninguno**, no tiene `@login_required`. Visual: botón para superAdmin/staff. |
| `/send_recap/<perID>` ([app/app/urls.py:106](../../app/app/urls.py#L106)) | `send_recap_brevo` [app/workOrder/views.py:6464](../../app/workOrder/views.py#L6464) | `landing.html` o redirect | POST (campo `Employees`) | Servidor: login. |
| `/send_recap_emp/<perID>/<empID>` ([app/app/urls.py:107](../../app/app/urls.py#L107)) | `send_recap_emp_brevo` [app/workOrder/views.py:6555](../../app/workOrder/views.py#L6555) | `landing.html` o redirect | GET (envía correo) | Servidor: login. |
| `/get_summary/<perID>` ([app/app/urls.py:108](../../app/app/urls.py#L108)) | `get_summary` [app/workOrder/views.py:7197](../../app/workOrder/views.py#L7197) | Excel `.xls`, hojas Summary, UPLOAD y Balance | GET | Servidor: login y filtro por location (solo `Employee.Location`, ignora `employeeLocation`) [app/workOrder/views.py:7208](../../app/workOrder/views.py#L7208). |
| `/payroll_detail/<id>` ([app/app/urls.py:116](../../app/app/urls.py#L116)) | `payroll_detail` [app/workOrder/views.py:8050](../../app/workOrder/views.py#L8050) | `payroll_detail.html` | GET | Servidor: login. Muestra el payroll y el balance de una orden (`workOrder`). |
| `/payroll_employee_report/<empID>/` ([app/app/urls.py:171](../../app/app/urls.py#L171)) | `payroll_employee_report` [app/workOrder/views.py:10413](../../app/workOrder/views.py#L10413) | `payroll_employee_report.html` | GET, POST | Servidor: login. Visual: menú Reports para superAdmin/admin/staff ([app/templates/partials/sidebar.html:145](../../app/templates/partials/sidebar.html#L145), [app/templates/partials/sidebar.html:152](../../app/templates/partials/sidebar.html#L152)). |
| `/get_summary_by_employee/<d1>/<d2>/<empID>/<LocationID>/<Tipo>` ([app/app/urls.py:172](../../app/app/urls.py#L172)) | `get_summary_by_employee` [app/workOrder/views.py:10491](../../app/workOrder/views.py#L10491) | Excel `.xls` (Tipo≠0) o lista | GET | Servidor: login. Con `LocationID ≠ "0"` no valida la location [app/workOrder/views.py:10509](../../app/workOrder/views.py#L10509). |
| `/employee_list_pay_report/` ([app/app/urls.py:173](../../app/app/urls.py#L173)) | `employee_list_pay_report` [app/workOrder/views.py:10775](../../app/workOrder/views.py#L10775) | `employee_list_pay_report.html` | GET (htmx) | Servidor: login. Lista todos los empleados activos. |
| `/update_item_payout/` ([app/app/urls.py:184](../../app/app/urls.py#L184)) | `update_item_payout` [app/workOrder/views.py:11636](../../app/workOrder/views.py#L11636) | `landing.html` | GET (mutación masiva) | Servidor: login. Marcada como "Temp URL" ([app/app/urls.py:180](../../app/app/urls.py#L180)). |
| `/update_emp_payout/` ([app/app/urls.py:185](../../app/app/urls.py#L185)) | `update_emp_payout` [app/workOrder/views.py:11665](../../app/workOrder/views.py#L11665) | `landing.html` | GET (mutación masiva) | Servidor: login. "Temp URL". |
| `/orders_payroll/<dailyID>/<LocID>` ([app/app/urls.py:78](../../app/app/urls.py#L78)) | `orders_payroll` [app/workOrder/views.py:4510](../../app/workOrder/views.py#L4510) | `orders_payroll.html` | GET | Servidor: login. Selector de orden para un Daily: ver [workorder-produccion-diaria.md](workorder-produccion-diaria.md). |

Comando de gestión, sin URL: `python manage.py fix_emp_rate [--apply] [--verbose] [--billable-live]` ([app/workOrder/management/commands/fix_emp_rate.py:12](../../app/workOrder/management/commands/fix_emp_rate.py#L12)).

## Modelos

| Modelo | Definición | Campos clave | Notas |
|---|---|---|---|
| `period` | [app/workOrder/models.py:273](../../app/workOrder/models.py#L273) | `periodID`, `periodYear`, `fromDate`, `toDate`, `payDate`, `weekRange`, `status`, `approvedBy/approved_date`, `closedBy/closed_date` | `status` es un entero sin choices ([app/workOrder/models.py:280](../../app/workOrder/models.py#L280)). En el código: 1 = abierto, 2 = aprobado por supervisor ([app/workOrder/views.py:7981](../../app/workOrder/views.py#L7981)), 3 = cerrado ([app/workOrder/views.py:8010](../../app/workOrder/views.py#L8010)). `periodID = -1` es un periodo contenedor para DailyMob sin periodo ([app/workOrder/views.py:4496](../../app/workOrder/views.py#L4496)). |
| `payroll` | [app/workOrder/models.py:226](../../app/workOrder/models.py#L226) | `location`, `employee`, `date`, `prismID`, `workOrderId`, `PO`, `RT/OT/DT/IT`, `payroll`, `woId` (FK) | Todo es texto (`CharField`), sin FK a Employee ni Locations. Unique por location/employee/date/PID ([app/workOrder/models.py:254](../../app/workOrder/models.py#L254)). Solo lo escribe `upload_payroll`. Es payroll legado importado. |
| `payrollDetail` | [app/workOrder/models.py:257](../../app/workOrder/models.py#L257) | Mismas claves que `payroll`, más `item` y `quantity` | Unique incluye `item` ([app/workOrder/models.py:270](../../app/workOrder/models.py#L270)). Solo lo escribe `upload_payroll`. |
| `payrollAudit` | [app/workOrder/models.py:438](../../app/workOrder/models.py#L438) | `Location`, `Period`, `day`, `operationDetail`, `operationType` | Se escribe al borrar un Daily (`operationType="Delete"`) con el historial de `DailyAudit` ([app/workOrder/views.py:7776](../../app/workOrder/views.py#L7776)). |
| `employeeRecap` | [app/workOrder/models.py:471](../../app/workOrder/models.py#L471) | `Period`, `EmployeeID`, `recap` (FileField `upload_to="Recaps"`), `mailingDate` | Unique `(Period, EmployeeID)` ([app/workOrder/models.py:481](../../app/workOrder/models.py#L481)). |
| `logInAudit` | [app/workOrder/models.py:453](../../app/workOrder/models.py#L453) | `Period`, `EmployeeID`, `operationType`, `operationDetail`, flags de rol | Registra accesos, cierre y reapertura de periodo y acciones bloqueadas (`Blocked-ClosedPeriod`) ([app/workOrder/views.py:4752](../../app/workOrder/views.py#L4752)). |
| `DailyEmployee` (campos de payroll) | [app/workOrder/models.py:348](../../app/workOrder/models.py#L348) | `per_to_pay`, `regular_hours/ot_hour/double_time`, `rt_pay/ot_pay/dt_pay`, `own_vehicle_pay`, `payout`, `emp_rate` ([app/workOrder/models.py:368](../../app/workOrder/models.py#L368)), `production`, `billableHours` | `emp_rate` es el snapshot de tarifa por fila. El modelo completo está en [workorder-produccion-diaria.md](workorder-produccion-diaria.md). |

Las fuentes de tarifa son `Locations.employee_rate` ([app/workOrder/models.py:47](../../app/workOrder/models.py#L47)) y `Employee.hourly_rate`, que es un `CharField` ([app/workOrder/models.py:61](../../app/workOrder/models.py#L61)). Ver [workorder-catalogos.md](workorder-catalogos.md).

## Roles con acceso

- **Control en servidor:** solo `@login_required` en todas las vistas del flujo, salvo `recap`, que ni siquiera lo tiene ([app/workOrder/views.py:5815](../../app/workOrder/views.py#L5815)). Ninguna vista de payroll consulta `is_superAdmin`, `is_admin`, `is_manager`, `is_supervisor` ni `is_read_only` para autorizar. Las pruebas cierran y reabren periodos con un usuario sin flags ([app/workOrder/tests_emp_rate.py:36](../../app/workOrder/tests_emp_rate.py#L36), [app/workOrder/tests_emp_rate.py:607](../../app/workOrder/tests_emp_rate.py#L607)).
- **Alcance por location en servidor**, solo en algunas vistas de lectura:
  - `location_period_list`: staff/superAdmin ven todas; el resto ve `Employee.Location` más `employeeLocation` ([app/workOrder/views.py:4288](../../app/workOrder/views.py#L4288)).
  - `get_summary`: igual, pero solo con `Employee.Location` ([app/workOrder/views.py:7201](../../app/workOrder/views.py#L7201)).
  - `payroll_employee_report` y `get_summary_by_employee`: superAdmin ve todas; el resto ve su location más `employeeLocation` ([app/workOrder/views.py:10421](../../app/workOrder/views.py#L10421), [app/workOrder/views.py:10498](../../app/workOrder/views.py#L10498)). Si se pasa una `LocationID` concreta no se valida.
- **Bloqueo por periodo cerrado (servidor):** `_closed_period_guard` devuelve 403 en las mutaciones de Daily/DailyEmployee/DailyItem/Docs cuando `period.status == 3` ([app/workOrder/views.py:4729](../../app/workOrder/views.py#L4729)). No se aplica al POST de `/payroll/...`.
- **Control solo visual:**
  - Menú Periods y Reports: superAdmin/admin/staff ([app/templates/partials/sidebar.html:124](../../app/templates/partials/sidebar.html#L124), [app/templates/partials/sidebar.html:145](../../app/templates/partials/sidebar.html#L145)).
  - Menú Payroll: manager/admin/superAdmin/supervisor/staff ([app/templates/partials/sidebar.html:159](../../app/templates/partials/sidebar.html#L159)).
  - Acciones del periodo (recap, aprobar, cerrar, reabrir): superAdmin/staff ([app/templates/location_period_list.html:48](../../app/templates/location_period_list.html#L48)).
  - Edición en `payroll.html`: superAdmin/staff o periodo abierto ([app/templates/payroll.html:707](../../app/templates/payroll.html#L707)).
- **`is_read_only`:** solo se aplica en el cliente. `index.html` carga `readonly-styles.css` y expone `emp.is_read_only` a JS ([app/templates/index.html:41](../../app/templates/index.html#L41), [app/templates/index.html:55](../../app/templates/index.html#L55)), y `static/js/readonly-controls.js` deshabilita los controles. No hay chequeo en las vistas.

## Reglas de negocio

1. **Periodo activo:** casi todas las vistas usan `period.objects.filter(status__in=(1,2)).first()` como periodo actual, sin `order_by` ([app/workOrder/views.py:187](../../app/workOrder/views.py#L187)). La pantalla `payroll` con `perID = 0` usa solo `status=1` ([app/workOrder/views.py:5019](../../app/workOrder/views.py#L5019)).
2. **Aprobación de supervisor:** un POST pone `status = 2` y registra `approvedBy` y `approved_date` ([app/workOrder/views.py:7981](../../app/workOrder/views.py#L7981)).
3. **Cierre:**
   - Antes de cerrar se ejecuta `_payroll_close_issues`, que bloquea si hay filas `DailyEmployee` sin `emp_rate > 0`, sin items en el Daily y con horas > 0 ([app/workOrder/views.py:4774](../../app/workOrder/views.py#L4774), [app/workOrder/views.py:8005](../../app/workOrder/views.py#L8005)). Muestra hasta 5 errores.
   - Las filas con items o sin horas no bloquean ([app/workOrder/tests_emp_rate_coverage.py:27](../../app/workOrder/tests_emp_rate_coverage.py#L27), [app/workOrder/tests_emp_rate_coverage.py:51](../../app/workOrder/tests_emp_rate_coverage.py#L51)).
   - Si no hay errores pone `status = 3`, registra `closedBy` y `closed_date` y escribe `logInAudit` "Close Period" ([app/workOrder/views.py:8010](../../app/workOrder/views.py#L8010)).
   - No exige que el periodo esté en `status = 2`.
4. **Creación automática del siguiente periodo:**
   - Ocurre al cerrar si no existe otro periodo posterior con estado 1 o 2 ([app/workOrder/views.py:8018](../../app/workOrder/views.py#L8018)).
   - `create_period` calcula 14 días (`fromDate = toDate anterior + 1`, `toDate = +13`), `payDate = toDate + 7` y `weekRange = "W<isoweek>-<isoweek>"`. `periodID` vuelve a 1 cuando cambia el año de `payDate` ([app/workOrder/views.py:4457](../../app/workOrder/views.py#L4457)).
   - Mueve al nuevo periodo los `DailyMob` del periodo `-1` cuyo día cae en el rango ([app/workOrder/views.py:4496](../../app/workOrder/views.py#L4496)).
5. **Reapertura:** `open_period` pone `status = 1` y escribe `logInAudit` "Reopen Period", sin confirmación en servidor ([app/workOrder/views.py:8040](../../app/workOrder/views.py#L8040)). Probado en [app/workOrder/tests_emp_rate.py:607](../../app/workOrder/tests_emp_rate.py#L607).
6. **Bloqueo de periodo cerrado:**
   - `_closed_period_guard` devuelve 403, o JSON 403 si la petición es AJAX, y audita en `DailyAudit` y `logInAudit` con `operationType="Blocked-ClosedPeriod"` ([app/workOrder/views.py:4729](../../app/workOrder/views.py#L4729)). Probado en [app/workOrder/tests_emp_rate.py:538](../../app/workOrder/tests_emp_rate.py#L538).
   - `update_ptp_Emp` no recalcula si el periodo está cerrado ([app/workOrder/views.py:4924](../../app/workOrder/views.py#L4924)).
7. **Cálculo de pago por empleado** (`update_ptp_Emp`, [app/workOrder/views.py:4920](../../app/workOrder/views.py#L4920)):
   - Con `split`, `per_to_pay = 100 / nº de empleados` ([app/workOrder/views.py:4930](../../app/workOrder/views.py#L4930)).
   - Si el Daily tiene items: `payout = production = suma(DailyItem.total) × per_to_pay / 100`. Con `is_own_vehicle` se suma el 5 % de la producción total ([app/workOrder/views.py:4982](../../app/workOrder/views.py#L4982)).
   - Si no tiene items: `rt = RT × rate`, `ot = OT × rate × 1.5`, `dt = DT × rate × 2` ([app/workOrder/views.py:4986](../../app/workOrder/views.py#L4986)).
   - En ambos casos se suman `on_call` y `bonus`. `Daily.total_pay = round(Σ per_to_pay)`.
8. **Snapshot `emp_rate`:**
   - Se fija al crear un `DailyEmployee` con `resolve_employee_rate(location, employee)`. Si no hay tarifa válida se rechaza ([app/workOrder/views.py:5390](../../app/workOrder/views.py#L5390)).
   - Al editar se conserva, salvo que cambie el empleado o el snapshot sea nulo o ≤ 0 ([app/workOrder/views.py:5451](../../app/workOrder/views.py#L5451)).
   - La tarifa de la location tiene prioridad sobre `hourly_rate`, y las tarifas ≤ 0 o vacías son inválidas ([app/utils/rates.py:13](../../app/utils/rates.py#L13)). Probado en [app/workOrder/tests_emp_rate.py:623](../../app/workOrder/tests_emp_rate.py#L623) y [app/workOrder/tests_emp_rate.py:632](../../app/workOrder/tests_emp_rate.py#L632).
9. **El payroll usa el snapshot, no la tarifa viva:**
   - Cambiar `hourly_rate` o `employee_rate` no altera el payroll existente ([app/workOrder/tests_emp_rate.py:126](../../app/workOrder/tests_emp_rate.py#L126), [app/workOrder/tests_emp_rate_coverage.py:270](../../app/workOrder/tests_emp_rate_coverage.py#L270)).
   - Un Daily con items no pone el snapshot a cero ([app/workOrder/tests_emp_rate.py:147](../../app/workOrder/tests_emp_rate.py#L147)).
   - Si se borran los items, se paga por horas con el snapshot ([app/workOrder/tests_emp_rate.py:164](../../app/workOrder/tests_emp_rate.py#L164)).
10. **Fallback en payroll:** si `emp_rate` es nulo o ≤ 0, `update_ptp_Emp` usa `resolve_employee_rate` y **persiste** ese valor como snapshot ([app/workOrder/views.py:4969](../../app/workOrder/views.py#L4969)). Probado en [app/workOrder/tests_emp_rate.py:183](../../app/workOrder/tests_emp_rate.py#L183), [app/workOrder/tests_emp_rate_coverage.py:97](../../app/workOrder/tests_emp_rate_coverage.py#L97) y [app/workOrder/tests_emp_rate_coverage.py:116](../../app/workOrder/tests_emp_rate_coverage.py#L116).
11. **La facturación no usa fallback:** `_billing_rate` usa solo el snapshot y devuelve 0 (y registra un error en el log) si falta ([app/workOrder/views.py:4704](../../app/workOrder/views.py#L4704)). Probado en [app/workOrder/tests_emp_rate.py:792](../../app/workOrder/tests_emp_rate.py#L792). Esto contradice la frase "live rate as fallback" de `CLAUDE.md`. Detalle en [workorder-facturacion.md](workorder-facturacion.md).
12. **POST de `/payroll/...`:** actualiza en el Daily `supervisor`, `split_paymet` y `own_vehicle`, recalcula con `update_ptp_Emp` (dos veces) y, si hay orden, cambia `workOrder.WCSup` y audita en `DailyAudit` ([app/workOrder/views.py:5162](../../app/workOrder/views.py#L5162)).
13. **Recap PDF:**
   - `recap` genera un PDF por cada empleado con filas en el periodo y lo guarda en `employeeRecap` ([app/workOrder/views.py:5815](../../app/workOrder/views.py#L5815)).
   - `make_recap_pdf` agrupa por location, usa los `rt_pay/ot_pay/dt_pay` almacenados solo si el Daily no tiene items, toma OV de `own_vehicle_pay` y no muestra DT ([app/workOrder/views.py:5851](../../app/workOrder/views.py#L5851), [app/workOrder/views.py:5913](../../app/workOrder/views.py#L5913)).
14. **Envío de recaps:**
   - El remitente es `request.user.email`, luego `Employee.email` y por último `DEFAULT_FROM_EMAIL` ([app/workOrder/views.py:6445](../../app/workOrder/views.py#L6445)).
   - Se valida el remitente contra Brevo y, si la verificación no está disponible, se confirma la entrega por eventos. `mailingDate` solo se fija si se entregó ([app/workOrder/views.py:6475](../../app/workOrder/views.py#L6475)).
   - Si el PDF no existe en disco, se regenera ([app/workOrder/views.py:6507](../../app/workOrder/views.py#L6507)).
15. **Resumen Excel del periodo (`get_summary`):** la hoja Summary calcula RT$/OT$ con el `emp_rate` de la fila. Si `emp_rate` es nulo deja esas columnas en blanco y no usa fallback ([app/workOrder/views.py:7279](../../app/workOrder/views.py#L7279)). Las hojas UPLOAD ([app/workOrder/views.py:7429](../../app/workOrder/views.py#L7429)) y Balance ([app/workOrder/views.py:7568](../../app/workOrder/views.py#L7568)) siguen la misma regla. Cada hoja atrapa sus excepciones y escribe el error en la celda A1.
16. **Carga de payroll (Excel):**
   - Solo acepta `.xlsx` ([app/workOrder/views.py:203](../../app/workOrder/views.py#L203)).
   - Por fila crea un `payroll` y hasta 12 `payrollDetail` (pares item/cantidad en las columnas 22–45).
   - Si encuentra la orden por PID/WO/PO, le asigna Location y `WCSup` y la pasa a `Status='2'` ([app/workOrder/views.py:402](../../app/workOrder/views.py#L402)).
17. **Recalculo masivo (URLs temporales):**
   - `update_item_payout` rellena `DailyItem.emp_payout = total/quantity` y `price` en **todos** los DailyItem ([app/workOrder/views.py:11643](../../app/workOrder/views.py#L11643)).
   - `update_emp_payout` recorre los Daily de periodos no cerrados ([app/workOrder/views.py:11673](../../app/workOrder/views.py#L11673)), recalcula las horas y, cuando `production` es nulo, calcula la tarifa como `payout / regular_hours` (sin usar `resolve_employee_rate`) ([app/workOrder/views.py:11718](../../app/workOrder/views.py#L11718)).
18. **`fix_emp_rate`:**
   - En seco por defecto; `--apply` escribe dentro de `transaction.atomic` ([app/workOrder/management/commands/fix_emp_rate.py:124](../../app/workOrder/management/commands/fix_emp_rate.py#L124)).
   - Modo por defecto: filas con `emp_rate` nulo o 0 y sin items. La tarifa es `(payout − on_call − bonus − own_vehicle_pay) / (RT + 1.5·OT + 2·DT)` ([app/workOrder/management/commands/fix_emp_rate.py:70](../../app/workOrder/management/commands/fix_emp_rate.py#L70)).
   - `--billable-live`: filas con `billableHours=True` y `Status ≠ 4` (Removed); la tarifa es `Employee.hourly_rate` ([app/workOrder/management/commands/fix_emp_rate.py:37](../../app/workOrder/management/commands/fix_emp_rate.py#L37)).
   - Probado en [app/workOrder/tests_emp_rate.py:676](../../app/workOrder/tests_emp_rate.py#L676), [app/workOrder/tests_emp_rate.py:839](../../app/workOrder/tests_emp_rate.py#L839) y [app/workOrder/tests_emp_rate_coverage.py:64](../../app/workOrder/tests_emp_rate_coverage.py#L64).
19. **Borrado de Daily:** guarda el historial en `payrollAudit` y marca el `DailyMob` origen con `Status = 6` ([app/workOrder/views.py:7776](../../app/workOrder/views.py#L7776), [app/workOrder/views.py:7793](../../app/workOrder/views.py#L7793)).

## Conexión con otros módulos

- [workorder-produccion-diaria.md](workorder-produccion-diaria.md): `Daily`, `DailyEmployee` y `DailyItem` son la fuente de todos los cálculos. Las vistas `create_daily_emp` y `update_daily_emp` fijan el snapshot, y `_closed_period_guard` protege sus mutaciones.
- [workorder-facturacion.md](workorder-facturacion.md): estimate e invoice usan `_billing_rate` (solo snapshot) y `_billing_rate_issues` ([app/workOrder/views.py:2782](../../app/workOrder/views.py#L2782), [app/workOrder/views.py:2865](../../app/workOrder/views.py#L2865)).
- [workorder-catalogos.md](workorder-catalogos.md): `Locations.employee_rate` y `Employee.hourly_rate` como fuentes de tarifa, e `itemPrice.emp_payout`.
- [workorder-ordenes.md](workorder-ordenes.md): `upload_payroll` y el POST de `/payroll/...` modifican `workOrder.WCSup`, `Location` y `Status`. `payroll_detail` calcula el balance de la orden.
- [mobile.md](mobile.md):
  - Un `Daily` web puede venir de un `DailyMob` (`Daily.mobile_id`). La pantalla payroll muestra `mobileInfo` ([app/workOrder/views.py:5121](../../app/workOrder/views.py#L5121)).
  - `create_period` reasigna los `DailyMob` del periodo `-1`.
  - `delete_daily` marca el `DailyMob` como borrado.
  - La aprobación de timesheets móviles (`/mobile/approve_timesheet/`, [app/mobile/views.py:2306](../../app/mobile/views.py#L2306)) aplica la misma regla de tarifa ([app/workOrder/tests_emp_rate_coverage.py:165](../../app/workOrder/tests_emp_rate_coverage.py#L165)).
  - El sidebar de Payroll enlaza a `/mobile/supervisor_list/` y `/mobile/approved_dailies/`.
- [utils.md](utils.md): `resolve_employee_rate`/`valid_rate` ([app/utils/rates.py:1](../../app/utils/rates.py#L1)) y el envío por Brevo (`send_email_via_brevo_with_attachment`, importado en [app/workOrder/views.py:20](../../app/workOrder/views.py#L20)).
- [authentication.md](authentication.md): el home calcula los totales de payroll con `calculate_payroll` ([app/authentication/views.py:19](../../app/authentication/views.py#L19)).

## Riesgos

1. **Fuga de credenciales:** ante cualquier excepción, `send_recap_emp_brevo` muestra en pantalla `settings.EMAIL_HOST_PASSWORD` ([app/workOrder/views.py:6632](../../app/workOrder/views.py#L6632)).
2. **`recap` sin autenticación:** cualquier visitante anónimo puede disparar la generación de PDFs de todos los empleados del periodo y sobrescribir `employeeRecap` ([app/workOrder/views.py:5815](../../app/workOrder/views.py#L5815)).
3. **Sin autorización por rol en acciones críticas:** cualquier usuario autenticado, incluido `is_read_only` o un supervisor, puede aprobar, cerrar o reabrir periodos y enviar recaps llamando la URL directamente ([app/workOrder/views.py:7968](../../app/workOrder/views.py#L7968), [app/workOrder/views.py:7992](../../app/workOrder/views.py#L7992), [app/workOrder/views.py:8030](../../app/workOrder/views.py#L8030)). Los botones solo se ocultan en el template.
4. **`open_period` cambia el estado por GET:** reabre un periodo cerrado sin POST ni CSRF; un enlace o un prefetch basta ([app/workOrder/views.py:8040](../../app/workOrder/views.py#L8040)).
5. **El POST de `/payroll/...` no respeta el periodo cerrado:** no llama a `_closed_period_guard`. En periodo cerrado `update_ptp_Emp` devuelve 0, así que se guarda `Daily.total_pay = 0` y se cambian el supervisor, el split, `own_vehicle` y `workOrder.WCSup` ([app/workOrder/views.py:5170](../../app/workOrder/views.py#L5170), [app/workOrder/views.py:5180](../../app/workOrder/views.py#L5180), [app/workOrder/views.py:4924](../../app/workOrder/views.py#L4924)).
6. **IDOR de location:**
   - `/payroll/...` con `LocID > 0` ([app/workOrder/views.py:5035](../../app/workOrder/views.py#L5035)), `get_summary_by_employee` con `LocationID ≠ 0` ([app/workOrder/views.py:10509](../../app/workOrder/views.py#L10509)) y `payroll_audit_delete` ([app/workOrder/views.py:7958](../../app/workOrder/views.py#L7958)) aceptan cualquier location.
   - `payroll_detail` y `payroll_audit` aceptan cualquier id ([app/workOrder/views.py:8057](../../app/workOrder/views.py#L8057), [app/workOrder/views.py:7868](../../app/workOrder/views.py#L7868)).
7. **Recap guardado en el periodo equivocado:** `recap` genera el PDF de `perID` pero lo guarda con `Period =` periodo activo ([app/workOrder/views.py:5821](../../app/workOrder/views.py#L5821), [app/workOrder/views.py:5831](../../app/workOrder/views.py#L5831)). Para periodos no activos, `location_period_list` y `send_recap` (que filtran por `perID`) no lo encuentran o envían uno viejo.
8. **Mutaciones masivas por GET sin rol:**
   - `update_item_payout` toca todos los `DailyItem`, incluidos los de periodos cerrados, y divide por `quantity`, que puede ser 0 ([app/workOrder/views.py:11651](../../app/workOrder/views.py#L11651)).
   - `update_emp_payout` guarda `empD2` con horas nuevas y luego `empD`, cargado antes, con horas viejas, lo que revierte el recálculo cuando `production` es nulo ([app/workOrder/views.py:11712](../../app/workOrder/views.py#L11712), [app/workOrder/views.py:11730](../../app/workOrder/views.py#L11730)).
   - `/truncateData/` borra todas las órdenes, `payroll` y `payrollDetail` solo con login ([app/app/urls.py:32](../../app/app/urls.py#L32), [app/workOrder/views.py:1000](../../app/workOrder/views.py#L1000)).
9. **`fix_emp_rate` ignora periodos cerrados y la tarifa de location:**
   - Modifica snapshots de periodos ya cerrados ([app/workOrder/management/commands/fix_emp_rate.py:48](../../app/workOrder/management/commands/fix_emp_rate.py#L48)).
   - `--billable-live` usa solo `hourly_rate` y no `resolve_employee_rate`, lo que no es coherente con el resto del sistema ([app/workOrder/management/commands/fix_emp_rate.py:63](../../app/workOrder/management/commands/fix_emp_rate.py#L63)).
10. **Bugs en `upload_payroll`:**
    - `countUpdatedR` no está inicializada; el `NameError` cae al `except` exterior y cuenta como rechazada una fila que sí se guardó ([app/workOrder/views.py:411](../../app/workOrder/views.py#L411)).
    - Ninguna fila usa transacción.
    - La variable `emp` del usuario se sobrescribe con el supervisor de la fila y se pasa al template ([app/workOrder/views.py:398](../../app/workOrder/views.py#L398)).
11. **Errores 500 por usuarios sin `Employee` o sin location:** en `location_period_list` y `get_summary`, `loca` queda indefinida para usuarios que no son staff y no tienen `Employee` ([app/workOrder/views.py:4288](../../app/workOrder/views.py#L4288), [app/workOrder/views.py:7201](../../app/workOrder/views.py#L7201)). `payroll_employee_report` y `get_summary_by_employee` fallan si `emp.Location` es None ([app/workOrder/views.py:10427](../../app/workOrder/views.py#L10427)).
12. **`send_recap_brevo`:**
    - `empSelected != 0` compara un string con un int y siempre es verdadero.
    - Si falta `Employees`, `.split` lanza una excepción y el `except` referencia `per`, que no está definida, lo que provoca un 500 ([app/workOrder/views.py:6469](../../app/workOrder/views.py#L6469)).
13. **Rendimiento:** `location_period_list`, `get_summary` y `recap` hacen consultas N+1 por location, daily, empleado e item, y recorren `Employee.objects.all()` ([app/workOrder/views.py:4432](../../app/workOrder/views.py#L4432), [app/workOrder/views.py:5820](../../app/workOrder/views.py#L5820)). El envío de recaps es síncrono contra la API de Brevo dentro de la petición.
14. **Periodo activo ambiguo:** `.first()` sin orden sobre `status__in=(1,2)` puede devolver cualquier periodo si hay más de uno abierto ([app/workOrder/views.py:187](../../app/workOrder/views.py#L187)). `close_payroll` cierra en cualquier estado, sin exigir la aprobación (2) ([app/workOrder/views.py:8004](../../app/workOrder/views.py#L8004)).
15. **Código muerto o inconsistente:**
    - `get_summary_by_employee` fija `per = period id 31` ([app/workOrder/views.py:10545](../../app/workOrder/views.py#L10545)).
    - `payroll_employee_report` registra el acceso como "Invoice Monthly Report" ([app/workOrder/views.py:10441](../../app/workOrder/views.py#L10441)) y, en el POST, filtra por el `empID` de la URL y no por el empleado del formulario ([app/workOrder/views.py:10468](../../app/workOrder/views.py#L10468)).
    - `make_recap_pdf` suma `payout` sin validar `None` ([app/workOrder/views.py:5984](../../app/workOrder/views.py#L5984)).

## Sin confirmar

- El significado de negocio de `period.status` (1/2/3) se infiere del código; el modelo no define choices (sin confirmar).
- Si `upload_payroll`, `update_item_payout` y `update_emp_payout` se siguen usando en producción: el menú de carga está comentado y las otras dos están marcadas como "Temp URL" (sin confirmar).
- Si `payroll_employee_report` cambia la URL con JS para que `empID` coincida con el empleado elegido en el formulario (sin confirmar).
- Si `readonly-controls.js` se carga en todas las pantallas de payroll; solo se verificó su activación en `templates/index.html` (sin confirmar).
- El template `payroll_audit_delete.html` no tiene referencias en las vistas revisadas; parece sin uso (sin confirmar).
- El comportamiento de xhtml2pdf y Brevo en tiempo de ejecución, y si `confirm_delivery_or_reject` bloquea la petición mucho tiempo (sin confirmar; ver [utils.md](utils.md)).
- La afirmación de `CLAUDE.md` sobre un fallback a la tarifa viva en facturación no coincide con el código ni con las pruebas ([app/workOrder/tests_emp_rate.py:792](../../app/workOrder/tests_emp_rate.py#L792)). Puede referirse a otra ruta de cálculo no revisada aquí (sin confirmar).
