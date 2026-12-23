# Guía de usuario: Inventario de activos para gerentes de localización

Esta guía es para el gerente de una localización. Explica cómo entregar, devolver y cambiar equipos, uniformes y vehículos del personal de su localización, y cómo registrar el material de consumo de sus obras.

La pantalla del sistema está en inglés. En esta guía los nombres de botones, menús y campos aparecen tal como se ven en la pantalla. Los botones se muestran en mayúsculas, por ejemplo **ASSIGN** o **SAVE**.

## Antes de empezar

- Entre al sistema con su usuario y contraseña. El menú de inventario está en la barra lateral izquierda, en **Asset Inventory**.
- Usted trabaja solo con **su localización**, la que aparece junto a su nombre en la parte superior de la pantalla. No puede elegir otra.
- En el inventario usted ve:
  - los activos entregados a personal de su localización;
  - los activos **disponibles en la bodega central** (**Central Warehouse**), que son los únicos que puede entregar.
- Usted no ve costos, proveedores ni la configuración del inventario. Tampoco puede dar de alta activos nuevos. Para eso, comuníquese con un administrador del inventario.

### Qué se puede deshacer

Cada entrega, devolución, cambio de responsable, reposición de uniforme y movimiento de consumibles queda registrado en el historial, **y no se puede borrar ni editar**. Si se equivoca, corrija con una operación nueva:

| Error | Cómo corregirlo |
|---|---|
| Entregó un activo a la persona equivocada | Use **Reasignar un activo** para pasarlo a la persona correcta |
| Registró una devolución por error | Vuelva a entregar el activo con **Entregar un activo** |
| Registró una cantidad equivocada de consumible | Use **Ajustar el saldo de un lote** |

El registro original sigue visible en el historial.

## Índice de tareas

1. [Consultar el panel del inventario](#1-consultar-el-panel-del-inventario)
2. [Buscar un activo](#2-buscar-un-activo)
3. [Entregar un activo a un empleado](#3-entregar-un-activo-a-un-empleado)
4. [Registrar la devolución de un activo](#4-registrar-la-devolución-de-un-activo)
5. [Reasignar un activo a otro empleado](#5-reasignar-un-activo-a-otro-empleado)
6. [Revisar devoluciones pendientes de personal que salió](#6-revisar-devoluciones-pendientes-de-personal-que-salió)
7. [Reponer un uniforme](#7-reponer-un-uniforme)
8. [Entregar un vehículo](#8-entregar-un-vehículo)
9. [Registrar la devolución de un vehículo](#9-registrar-la-devolución-de-un-vehículo)
10. [Revisar documentos de vehículos por vencer](#10-revisar-documentos-de-vehículos-por-vencer)
11. [Recibir material de consumo](#11-recibir-material-de-consumo)
12. [Registrar el consumo de material](#12-registrar-el-consumo-de-material)
13. [Registrar la devolución de material sobrante](#13-registrar-la-devolución-de-material-sobrante)
14. [Ajustar el saldo de un lote](#14-ajustar-el-saldo-de-un-lote)
15. [Revisar la conciliación de consumibles](#15-revisar-la-conciliación-de-consumibles)
16. [Generar y exportar reportes](#16-generar-y-exportar-reportes)
17. [Consultar mis propios activos](#17-consultar-mis-propios-activos)
18. [Asignar el número de inventario a un equipo escaneado](#18-asignar-el-número-de-inventario-a-un-equipo-escaneado)

---

## 1. Consultar el panel del inventario

**Cuándo se usa:** para ver de un vistazo cuántos activos hay, cuántos están entregados y qué devoluciones están pendientes en su localización.

1. En la barra lateral, abra **Asset Inventory** y haga clic en **Dashboard**.
2. Revise los indicadores de la parte superior: **Assets**, **Available**, **Assigned**, **Discontinued / retired**, **Active assignments** y **Pending returns**.
3. Para ver todas las entregas, haga clic en **VIEW ALL**, en el recuadro **Recent active assignments**.
4. Para ver las devoluciones pendientes, haga clic en **VIEW ALL**, en el recuadro **Pending returns**.

**Resultado esperado:** ve los números y listados de su localización y de la bodega central.

![Panel del inventario](img/manager/manager-01-dashboard.png)

---

## 2. Buscar un activo

**Cuándo se usa:** para encontrar un equipo y ver su estado, a quién está entregado y su historial.

1. En la barra lateral, abra **Asset Inventory** › **Inventory** y haga clic en **Assets**.
2. Si lo necesita, elija un filtro: **Category**, **Status**, **Warehouse** o **Review**.
3. En **Search**, escriba el nombre, el número de inventario o el serial.
4. Haga clic en **FILTER**.
5. Haga clic en el nombre del activo para abrir su ficha.

**Resultado esperado:** la ficha muestra tres pestañas:
- **GENERAL**: datos del activo, entregas y movimientos.
- **TECHNICAL**: datos técnicos, solo en computadores y tablets.
- **HISTORY**: versiones y cambios.

En los computadores y tablets asignados a usted aparece además la pestaña **SOFTWARE**, con los programas instalados. En los demás equipos de su localización no aparece.

![Listado de activos](img/manager/manager-02-asset-list.png)

![Ficha de un activo disponible](img/manager/manager-03-asset-detail.png)

**Errores comunes**

| Problema | Solución |
|---|---|
| No encuentro un activo que sé que existe | Usted solo ve los activos entregados en su localización y los disponibles en la bodega central. Si está en otra bodega o en mantenimiento, pídale a un administrador que lo traslade a la bodega central. |

---

## 3. Entregar un activo a un empleado

**Cuándo se usa:** cuando un empleado de su localización recibe un equipo, mueble o uniforme disponible.

1. Busque el activo y abra su ficha (vea la tarea 2). Debe estar **Available** y en **Central Warehouse**.
2. Haga clic en **ASSIGN**.
3. En **Employee:**, elija al empleado. La lista solo muestra el personal de su localización.
4. En **Location:** aparece su localización. No hace falta cambiarla.
5. En **Assigned at:**, revise la fecha y hora de entrega. Por defecto es el momento actual.
6. Si lo necesita, escriba una nota en **Observations:**, por ejemplo el estado del equipo o los accesorios que entrega.
7. Haga clic en **SAVE**.

**Resultado esperado:** vuelve a la ficha del activo con el mensaje **Asset assigned.** El estado cambia a **Assigned**, y la entrega aparece en **Assignment history** y en **Assignments**.

![Formulario de entrega](img/manager/manager-04-assign-form.png)

![Entrega registrada](img/manager/manager-06-assign-ok.png)

**Errores comunes**

| Mensaje o problema | Qué significa | Solución |
|---|---|---|
| El empleado no aparece en **Employee:** | La lista solo muestra el personal de su localización | Si el empleado trabaja en su localización pero no aparece, pídale a un administrador que revise la localización del empleado. |
| *Managers can only assign available assets from the central warehouse.* | El activo no está en la bodega central | Pídale a un administrador que traslade el activo a la bodega central |
| *Only available assets can be assigned.* | El activo ya está entregado o no está disponible | Revise el estado en la ficha. Si ya está entregado a otra persona, use **Reasignar un activo**. |
| *Complete the inventory number before assigning this asset.* | El activo todavía no tiene número de inventario | Pídale a un administrador que registre el número de inventario |
| No veo el botón **ASSIGN** | El activo no está **Available** | Revise el estado del activo |

---

## 4. Registrar la devolución de un activo

**Cuándo se usa:** cuando un empleado entrega de vuelta un equipo, mueble o uniforme.

1. En la barra lateral, abra **Asset Inventory** › **Operations** y haga clic en **Assignments**.
2. En la pestaña **ACTIVE**, busque la fila del activo.
3. Haga clic en el botón amarillo de la flecha circular (devolver), en el extremo derecho de la fila.
   También puede abrir la ficha del activo y hacer clic en **RETURN**.
4. En **Reason:**, escriba el motivo de la devolución. Es obligatorio.
5. En **Returned at:**, revise la fecha y hora de devolución.
6. En **Final status:**, elija el estado en que queda el activo:
   - **Available**: queda disponible para otra entrega.
   - **Maintenance**: necesita reparación.
7. En **Destination warehouse:**, deje **Central Warehouse**.
8. Haga clic en **RETURN**.

**Resultado esperado:** vuelve al listado de entregas con el mensaje **Asset returned.** La entrega pasa al **HISTORY** como **Closed**.

![Listado de entregas](img/manager/manager-07-assignments.png)

![Formulario de devolución](img/manager/manager-09-return-form.png)

**Importante:** si elige **Maintenance**, o una bodega distinta de **Central Warehouse**, el activo deja de aparecer en sus listados y usted no podrá volver a entregarlo. Un administrador tendrá que devolverlo a la bodega central.

**Errores comunes**

| Mensaje o problema | Qué significa | Solución |
|---|---|---|
| *Only discontinued or retired assets can be moved to a discontinued warehouse.* | Eligió una bodega de descontinuados | Elija **Central Warehouse**. Si el activo está dañado sin arreglo, devuélvalo como **Maintenance** y avise a un administrador para que lo dé de baja. |
| *This field is required.* debajo de **Reason:** | Falta el motivo | Escriba el motivo |
| La fecha de devolución es anterior a la entrega | La devolución no puede ser anterior a la entrega | Corrija **Returned at:** |

---

## 5. Reasignar un activo a otro empleado

**Cuándo se usa:** cuando un activo pasa directamente de un empleado a otro, sin volver a bodega.

1. Abra **Asset Inventory** › **Operations** › **Assignments**.
2. En la pestaña **ACTIVE**, busque la fila del activo.
3. Haga clic en el botón azul de las dos personas (reasignar), en el extremo derecho de la fila.
4. Debajo del título **Reassign Asset** aparece quién tiene el activo ahora, con el texto *currently*.
5. En **Employee:**, elija al nuevo responsable.
6. Revise **Location:** y **Assigned at:**.
7. En **Reason:**, escriba el motivo del cambio. Es obligatorio.
8. Si lo necesita, complete **Observations:**.
9. Haga clic en **SAVE**.

**Resultado esperado:** vuelve al listado de entregas con el mensaje **Asset reassigned.** La entrega anterior queda cerrada en **HISTORY**, y la nueva aparece en **ACTIVE**.

![Formulario de reasignación](img/manager/manager-08-reassign-form.png)

**Errores comunes**

| Mensaje | Solución |
|---|---|
| El nuevo responsable no aparece en **Employee:** | La lista solo muestra el personal de su localización. Si trabaja en ella, pídale a un administrador que revise su localización. |
| *Managers can only reassign assets within their exact location.* | El activo está entregado en otra localización. Pídale a un administrador que lo reasigne. |
| *This field is required.* debajo de **Reason:** | Escriba el motivo |

---

## 6. Revisar devoluciones pendientes de personal que salió

**Cuándo se usa:** para recuperar los activos que siguen en manos de empleados que ya no están activos.

1. Abra **Asset Inventory** › **Operations** › **Assignments**.
2. Haga clic en la pestaña **PENDING RETURNS**.
3. Revise la columna **Termination date**, que muestra la fecha de salida del empleado. Si dice **No valid date**, la fecha registrada no se puede leer. Pídale a Recursos Humanos que la corrija.
4. Cuando recupere el activo, registre la devolución con el botón amarillo, como en la tarea 4.

**Resultado esperado:** el activo sale de la lista de pendientes.

![Devoluciones pendientes](img/manager/manager-26-pending-returns.png)

---

## 7. Reponer un uniforme

**Cuándo se usa:** cuando un empleado cambia una prenda por otra, por ejemplo por cambio de talla o por desgaste.

1. Busque la prenda entregada en **Asset Inventory** › **Inventory** › **Assets** o en **Uniforms**, y abra su ficha.
2. Haga clic en **REPLACE UNIFORM**.
3. En **New uniform:**, elija la prenda nueva. Solo aparecen prendas disponibles.
4. En **Reason:**, escriba el motivo. Es obligatorio.
5. Si lo necesita, complete **Observations:**.
6. Haga clic en **REPLACE**.

**Resultado esperado:** se abre la ficha de la prenda nueva con el mensaje **Uniform replaced.** La prenda nueva queda entregada al mismo empleado. En el campo **Replaces** aparece el código de la prenda anterior, que vuelve a quedar disponible.

![Listado de uniformes](img/manager/manager-10-uniforms.png)

![Reposición de uniforme](img/manager/manager-11-replace-uniform.png)

**Errores comunes**

| Mensaje o problema | Solución |
|---|---|
| La prenda que necesito no aparece en **New uniform:** | Solo aparecen prendas disponibles. Pídale a un administrador que registre la prenda. |
| *Managers can only assign available assets from the central warehouse.* | La prenda nueva no está en la bodega central. Pídale a un administrador que la traslade. |

---

## 8. Entregar un vehículo

**Cuándo se usa:** cuando un empleado de su localización recibe un vehículo.

1. En la barra lateral, abra **Asset Inventory** › **Inventory** y haga clic en **Vehicles**.
2. Haga clic en el nombre del vehículo. Debe estar **Available**.
3. Haga clic en **ASSIGN**.
4. Complete **Employee:**, **Assigned at:** y, si lo necesita, **Observations:**.
5. En **Initial mileage:**, escriba el kilometraje del tablero. Por defecto aparece el último registrado.
6. Haga clic en **SAVE**.

**Resultado esperado:** vuelve a la ficha del vehículo con el mensaje **Vehicle assigned.**

![Listado de vehículos](img/manager/manager-12-vehicles.png)

![Entrega de vehículo](img/manager/manager-13-assign-vehicle.png)

**Errores comunes**

| Mensaje | Solución |
|---|---|
| *Initial mileage cannot be lower than the current mileage.* | El kilometraje nunca puede bajar. Revise el tablero y escriba un valor igual o mayor al registrado. Si el registrado está mal, avise a un administrador. |
| El empleado no aparece en **Employee:** | La lista solo muestra el personal de su localización. Si trabaja en ella, pídale a un administrador que revise su localización. |

---

## 9. Registrar la devolución de un vehículo

**Cuándo se usa:** cuando un empleado devuelve un vehículo.

1. Abra la ficha del vehículo y haga clic en **RETURN**.
   También puede hacerlo desde **Assignments**, con el botón amarillo.
2. Complete **Reason:**, que es obligatorio, y **Returned at:**.
3. En **Final status:**, elija **Available** o **Maintenance**.
4. En **Destination warehouse:**, deje **Central Warehouse**.
5. En **Final mileage:**, escriba el kilometraje del tablero.
6. Haga clic en **RETURN**.

**Resultado esperado:** vuelve al listado de entregas con el mensaje **Vehicle returned.** El kilometraje del vehículo se actualiza.

![Devolución de vehículo](img/manager/manager-14-return-vehicle.png)

**Errores comunes:** el kilometraje final no puede ser menor que el inicial. Las mismas advertencias sobre **Maintenance** y las bodegas de la tarea 4 aplican aquí.

---

## 10. Revisar documentos de vehículos por vencer

**Cuándo se usa:** para anticipar el vencimiento del SOAT, la revisión tecnomecánica o el seguro.

1. Abra **Asset Inventory** › **Inventory** › **Vehicles**.
2. En **Documents due**, elija **Next 30 days**, **Next 60 days** o **Next 90 days**.
3. Haga clic en **FILTER**.

**Resultado esperado:** la columna **Documents** muestra cada documento con los días que le quedan, por ejemplo *SOAT 15d*.

---

## 11. Recibir material de consumo

**Cuándo se usa:** cuando llega a bodega material de instalación para una obra de su localización, como guantes, arneses o cable.

1. En la barra lateral, abra **Asset Inventory** › **Inventory** y haga clic en **Consumables**.
2. Haga clic en **RECEIVE**.
3. Complete los campos:
   - **Material:** el material recibido.
   - **Provider:** el proveedor.
   - **Warehouse:** la bodega donde se guarda.
   - **Project / work order:** la obra o proyecto. Es obligatorio para usted.
   - **Lot code:** el código del lote. Si ya existe un lote con el mismo material, código, bodega y proveedor, la cantidad se suma a ese lote.
   - **Quantity:** la cantidad recibida.
   - **Received date:** la fecha de recepción.
   - **Notes:** opcional.
4. Haga clic en **SAVE**.

**Resultado esperado:** se abre la ficha del lote con el mensaje **Consumable stock received.** **Received** y **On hand** suben en la cantidad recibida.

![Listado de consumibles](img/manager/manager-15-consumables.png)

![Formulario de recepción](img/manager/manager-17-receive-form.png)

**Errores comunes**

| Mensaje o problema | Solución |
|---|---|
| *This field is required.* | Falta un campo obligatorio. El mensaje aparece en rojo debajo del campo que falta. |
| El lote ya tiene otra obra asignada | Un lote solo pertenece a una obra. Use otro código de lote. |
| La obra no aparece en la lista | Solo aparecen las obras de su localización |

![Aviso de campo obligatorio](img/manager/manager-16-receive-error.png)

---

## 12. Registrar el consumo de material

**Cuándo se usa:** cuando una cuadrilla usa material de un lote en la obra.

1. Abra **Consumables** y haga clic en el nombre del material. También puede usar el botón del signo menos, en el extremo derecho de la fila.
2. En la ficha del lote, haga clic en **CONSUME**.
3. **Project / work order:** viene con la obra del lote.
4. En **Responsible employee:**, elija a quien recibe el material. La lista solo muestra el personal de su localización.
5. Complete **Quantity:**, la fecha y, si lo necesita, **Notes:**.
6. Haga clic en **SAVE**.

**Resultado esperado:** vuelve a la ficha del lote con el mensaje **Consumable stock consumed.** **On hand** baja en la cantidad consumida.

![Ficha del lote](img/manager/manager-18-lot-detail.png)

![Registro de consumo](img/manager/manager-19-consume-form.png)

**Errores comunes**

| Mensaje | Solución |
|---|---|
| *Consumption cannot exceed the available stock.* | La cantidad es mayor que **On hand**. Revise la cantidad o registre primero la recepción que falta. |

---

## 13. Registrar la devolución de material sobrante

**Cuándo se usa:** cuando la cuadrilla devuelve a bodega material que no usó.

1. Abra la ficha del lote y haga clic en **RETURN**.
2. Revise **Project / work order:** y elija en **Employee returning:** a quien devuelve el material. La lista solo muestra el personal de su localización.
3. Complete **Quantity:**, la fecha y, si lo necesita, **Notes:**.
4. Haga clic en **SAVE**.

**Resultado esperado:** vuelve a la ficha del lote con el mensaje **Consumable stock returned.** **On hand** sube.

![Devolución de consumible](img/manager/manager-20-return-consumable.png)

**Errores comunes**

| Mensaje | Qué significa | Solución |
|---|---|---|
| *You can return at most … consumed from this lot for this project.* | La cantidad supera lo que se consumió de ese lote en esa obra, menos lo ya devuelto | Escriba una cantidad igual o menor a la que indica el mensaje |
| *There is no consumed quantity left to return from this lot for this project.* | De ese lote no se consumió nada en esa obra, o ya se devolvió todo | Revise que el lote y **Project / work order:** sean los correctos |

---

## 14. Ajustar el saldo de un lote

**Cuándo se usa:** cuando el conteo físico no coincide con el sistema, por ejemplo por material dañado o perdido, o para corregir una cantidad mal registrada.

1. Abra la ficha del lote y haga clic en **ADJUST**.
2. En **Direction:**, elija **Increase** para sumar o **Decrease** para restar.
3. Complete **Quantity:** y **Reason:**. El motivo es obligatorio.
4. Revise la fecha y, si lo necesita, complete **Notes:**.
5. Haga clic en **SAVE**.

**Resultado esperado:** vuelve a la ficha del lote con el mensaje **Consumable stock adjusted.** El ajuste aparece en **Movements**.

![Ajuste de saldo](img/manager/manager-21-adjust.png)

![Movimientos del lote](img/manager/manager-22-lot-movements.png)

**Errores comunes:** un ajuste **Decrease** no puede ser mayor que **On hand**.

---

## 15. Revisar la conciliación de consumibles

**Cuándo se usa:** para confirmar que el saldo de cada lote coincide con sus movimientos.

1. Abra **Asset Inventory** › **Operations** y haga clic en **Reconciliation**. También puede usar el botón **RECONCILIATION** de **Consumables**.
2. Si lo necesita, use los filtros y marque **Mismatches only** para ver solo las diferencias. Haga clic en **FILTER**.

**Resultado esperado:** si todo cuadra, aparece *All visible lots reconcile with their movements.* y cada lote dice **Reconciled**. La columna **Expected** se calcula así:

> lo recibido (**Received**) + lo devuelto (**Returned**) + los ajustes a favor (**Adj +**) − lo consumido (**Consumed**) − los ajustes en contra (**Adj -**)

**Difference** es la diferencia contra el saldo real (**On hand**). Si un lote tiene diferencia, avise a un administrador.

![Conciliación](img/manager/manager-23-reconciliation.png)

---

## 16. Generar y exportar reportes

**Cuándo se usa:** para enviar o archivar el estado del inventario o los movimientos de material.

**Reporte de activos**

1. En la barra lateral, haga clic en **Reports**, o use el botón **REPORTS** del panel.
2. Filtre por **Category**, **Status**, **Warehouse**, **Employee**, **Location** o **Search**, y haga clic en **FILTER**. **CLEAR** quita los filtros.
3. Haga clic en **EXPORT CSV**, **EXPORT EXCEL** o **EXPORT PDF**.

**Reporte de movimientos de material**

1. Abra **Consumables** y haga clic en **MOVEMENT REPORT**.
2. Filtre por **Type**, **Material**, **Project** y fechas, y haga clic en **FILTER**.
3. Haga clic en **EXPORT CSV**, **EXPORT EXCEL** o **EXPORT PDF**.

El listado **Consumables** también tiene sus propios botones de exportación, para el saldo de los lotes.

**Resultado esperado:** se descarga el archivo con los mismos datos que ve en pantalla. Los reportes no incluyen costos.

![Reporte de activos](img/manager/manager-25-reports.png)

![Reporte de movimientos](img/manager/manager-24-movement-report.png)

**Nota:** los filtros **Employee** y **Location** solo muestran el personal y la localización que a usted le corresponden.

---

## 17. Consultar mis propios activos

**Cuándo se usa:** para ver los equipos que le entregaron a usted.

1. Abra **Asset Inventory** › **People** y haga clic en **My Assets**.

**Resultado esperado:** ve sus activos actuales y anteriores. Si no tiene ninguno, aparece *You have no assigned assets.* Si tiene un computador o tablet asignado, desde aquí puede escanearlo con **Scan this computer**. Si usa un computador de la empresa que no aparece en la lista, regístrelo con **SCAN A COMPUTER**. Los dos procesos se explican en la guía del empleado. Si alguien se trasladó un equipo suyo escaneándolo, aparece en **Transferred from you** y puede disputarlo durante 7 días mientras el equipo siga con esa persona; se explica en la guía del empleado, en la tarea "Disputar un traslado". En la ficha de ese equipo, la pestaña **SOFTWARE** muestra los programas instalados.

![Mis activos](img/manager/manager-27-my-assets.png)

---

## 18. Asignar el número de inventario a un equipo escaneado

**Cuándo se usa:** cuando un empleado de su localización registró un computador con **SCAN A COMPUTER** y el equipo quedó con la etiqueta **Pending review**, sin número de inventario.

1. Abra **Assets** y elija **Review** › **Pending review**.
2. Abra el equipo. En la ficha dice *Assigned by scan without an inventory number. Assign one to clear the review.*
3. En **Inventory number**:
   - Si el código se genera solo, haga clic en **GENERATE INVENTORY NUMBER**.
   - Si no, escriba el número de la etiqueta y haga clic en **ASSIGN**.

**Resultado esperado:** aparece *Inventory number … assigned.* y desaparece **Pending review**.

**Reglas:**
- Solo puede hacerlo con equipos asignados en su localización. Los equipos sin localización ("Pending location") los resuelve un administrador.
- El número debe ser único. Si el equipo ya tiene número, la opción no aparece; para cambiarlo, pida ayuda a un administrador.

---

## Glosario

| Término | Significado |
|---|---|
| Activo | Equipo, mueble, uniforme o vehículo con registro propio en el inventario |
| Asignación (entrega) | Registro de qué empleado tiene un activo, desde cuándo y en qué localización |
| Bodega central (**Central Warehouse**) | Bodega principal. Usted solo puede entregar activos que estén aquí. |
| **Available** / **Assigned** / **Maintenance** | Disponible / entregado / en reparación |
| Lote | Cantidad de un material de consumo con un mismo código, bodega y proveedor |
| **On hand** | Saldo actual del lote |
| Conciliación | Comparación entre el saldo de un lote y la suma de sus movimientos |
| Devolución pendiente | Activo que sigue entregado a un empleado que ya no está activo |

## Preguntas frecuentes

**¿Por qué no puedo entregar un activo a alguien de otra localización?**
Usted solo opera dentro de su propia localización. Para entregas en otra localización, comuníquese con el gerente de esa localización o con un administrador.

**Devolví un equipo con Maintenance y ya no lo encuentro. ¿Qué pasó?**
Usted solo ve los activos disponibles de la bodega central. Cuando el equipo esté reparado, un administrador debe devolverlo a la bodega central como disponible.

**¿Puedo dar de baja un equipo dañado?**
No. Devuélvalo con **Maintenance** y pídale a un administrador que lo descontinúe o lo retire.

**¿Puedo borrar una entrega o un consumo mal registrados?**
No. Corrija con una operación nueva, como se explica en **Qué se puede deshacer**.

**Al entrar a una pantalla aparece "Access denied". ¿Qué hago?**
Esa pantalla es solo para administradores. Use **GO BACK** para volver a la pantalla anterior, o **ASSET INVENTORY DASHBOARD** o **HOME** para ir al inicio. El menú lateral sigue disponible.

**No aparece el botón ASSIGN, RETURN o REPLACE UNIFORM.**
**ASSIGN** solo aparece si el activo está **Available**. **RETURN** y **REPLACE UNIFORM** solo aparecen si el activo está entregado. **REPLACE UNIFORM** solo aparece en uniformes.

**¿Por qué no veo los costos?**
Los costos solo los ven algunos administradores autorizados.
