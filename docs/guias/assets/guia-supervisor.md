# Guía de usuario: Inventario de activos para supervisores

Esta guía es para el supervisor de una localización. Usted puede **consultar** el inventario de su localización: activos, entregas, uniformes, vehículos, consumibles y reportes. No puede registrar ni modificar nada.

La pantalla del sistema está en inglés. En esta guía los nombres de botones, menús y campos aparecen tal como se ven en la pantalla. Los botones se muestran en mayúsculas, por ejemplo **FILTER** o **EXPORT PDF**.

## Antes de empezar

- Entre al sistema con su usuario y contraseña. El menú de inventario está en la barra lateral izquierda, en **Asset Inventory**.
- Usted ve la información de **su localización**, la que aparece junto a su nombre en la parte superior de la pantalla. Además ve los activos **disponibles en la bodega central** (**Central Warehouse**).
- Usted no ve costos, proveedores ni la configuración del inventario.
- Usted no puede entregar, devolver ni mover activos, ni registrar consumos. Para esas operaciones, comuníquese con el gerente de su localización o con un administrador del inventario.
- Como solo consulta, nada de lo que haga en estas pantallas cambia el inventario.

## Índice de tareas

1. [Consultar el panel del inventario](#1-consultar-el-panel-del-inventario)
2. [Buscar un activo y ver su ficha](#2-buscar-un-activo-y-ver-su-ficha)
3. [Descargar la ficha técnica de un computador o tablet](#3-descargar-la-ficha-técnica-de-un-computador-o-tablet)
4. [Consultar entregas, historial y devoluciones pendientes](#4-consultar-entregas-historial-y-devoluciones-pendientes)
5. [Consultar uniformes](#5-consultar-uniformes)
6. [Consultar vehículos y documentos por vencer](#6-consultar-vehículos-y-documentos-por-vencer)
7. [Consultar consumibles y stock bajo](#7-consultar-consumibles-y-stock-bajo)
8. [Revisar la conciliación y los movimientos de consumibles](#8-revisar-la-conciliación-y-los-movimientos-de-consumibles)
9. [Generar y exportar reportes](#9-generar-y-exportar-reportes)
10. [Consultar mis propios activos y escanear mi computador](#10-consultar-mis-propios-activos-y-escanear-mi-computador)

---

## 1. Consultar el panel del inventario

**Cuándo se usa:** para ver de un vistazo el estado del inventario de su localización.

1. En la barra lateral, abra **Asset Inventory** y haga clic en **Dashboard**.
2. Revise los indicadores **Assets**, **Available**, **Assigned**, **Discontinued / retired**, **Active assignments** y **Pending returns**.
3. Use **VIEW ALL** en **Recent active assignments** o en **Pending returns** para ver los listados completos.

**Resultado esperado:** ve las cifras de su localización y de la bodega central.

![Panel del supervisor](img/supervisor/supervisor-01-dashboard.png)

---

## 2. Buscar un activo y ver su ficha

**Cuándo se usa:** para saber dónde está un equipo, quién lo tiene y qué le ha pasado.

1. Abra **Asset Inventory** › **Inventory** y haga clic en **Assets**.
2. Si lo necesita, elija **Category**, **Status**, **Warehouse** o **Review**.
3. En **Search**, escriba el nombre, el número de inventario o el serial.
4. Haga clic en **FILTER**.
5. Haga clic en el nombre del activo.

**Resultado esperado:** se abre la ficha del activo con tres pestañas:
- **GENERAL**: datos, entregas y movimientos de bodega.
- **TECHNICAL**: datos técnicos, solo en computadores y tablets.
- **HISTORY**: versiones y cambios.

En los computadores y tablets asignados a usted aparece además la pestaña **SOFTWARE**, con los programas instalados. En los demás equipos de su localización no aparece.

La ficha no tiene botones de edición ni de entrega; solo **CLOSE**.

![Listado de activos](img/supervisor/supervisor-02-asset-list.png)

![Ficha de un activo](img/supervisor/supervisor-03-asset-detail.png)

**Errores comunes**

| Problema | Solución |
|---|---|
| No encuentro un activo | Usted solo ve los activos entregados en su localización y los disponibles en la bodega central |

---

## 3. Descargar la ficha técnica de un computador o tablet

**Cuándo se usa:** para consultar o compartir las características de un equipo: sistema operativo, procesador, memoria, discos y red.

1. Abra la ficha del computador o tablet (tarea 2).
2. Haga clic en la pestaña **TECHNICAL**.
3. Haga clic en **EXPORT PDF**.

**Resultado esperado:** se descarga un PDF con la ficha técnica. Si los campos aparecen con "—", el equipo todavía no se ha escaneado. Quien lo tenga asignado puede escanearlo desde **My Assets** (tarea 10).

![Pestaña técnica](img/supervisor/supervisor-04-technical-tab.png)

---

## 4. Consultar entregas, historial y devoluciones pendientes

**Cuándo se usa:** para saber qué tiene cada persona de su localización y qué falta por recuperar.

1. Abra **Asset Inventory** › **Operations** y haga clic en **Assignments**.
2. Elija una pestaña:
   - **ACTIVE**: entregas vigentes.
   - **PENDING RETURNS**: activos que siguen en manos de empleados que ya no están activos. La columna **Termination date** muestra la fecha de salida.
   - **HISTORY**: entregas ya cerradas.

**Resultado esperado:** ve los listados de su localización. Las filas no tienen botones de devolución ni de reasignación.

![Entregas](img/supervisor/supervisor-05-assignments.png)

Si un activo está en **PENDING RETURNS**, avise al gerente de su localización para que registre la devolución cuando lo recupere.

---

## 5. Consultar uniformes

**Cuándo se usa:** para ver las prendas disponibles y entregadas, con su talla y lote.

1. Abra **Asset Inventory** › **Inventory** y haga clic en **Uniforms**.
2. Si lo necesita, filtre por **Status** o escriba en **Search** y haga clic en **FILTER**.

**Resultado esperado:** ve el código, el nombre, la prenda y talla (**Garment / Size**), el lote, la bodega y el estado de cada prenda.

---

## 6. Consultar vehículos y documentos por vencer

**Cuándo se usa:** para revisar el kilometraje y anticipar el vencimiento del SOAT, la revisión tecnomecánica o el seguro.

1. Abra **Asset Inventory** › **Inventory** y haga clic en **Vehicles**.
2. Para ver solo los que tienen documentos por vencer, elija en **Documents due** la opción **Next 30 days**, **Next 60 days** o **Next 90 days**.
3. Haga clic en **FILTER**.

**Resultado esperado:** la columna **Documents** muestra cada documento con los días que le quedan, por ejemplo *SOAT 14d*.

![Vehículos](img/supervisor/supervisor-06-vehicles.png)

Si un documento está por vencer, avise al gerente de su localización o a un administrador.

---

## 7. Consultar consumibles y stock bajo

**Cuándo se usa:** para ver el saldo de material de las obras de su localización.

1. Abra **Asset Inventory** › **Inventory** y haga clic en **Consumables**.
2. Filtre por **Material**, **Warehouse**, **Provider**, **Project** o **Search**. Marque **Low stock only** para ver solo los lotes con saldo bajo.
3. Haga clic en **FILTER**.
4. Para ver los movimientos de un lote, haga clic en el nombre del material.

**Resultado esperado:** ve los lotes de las obras de su localización con su saldo (**On hand**) y su mínimo (**Min**). Si no hay ninguno, aparece *No consumable lots found.*

![Consumibles](img/supervisor/supervisor-07-consumables.png)

**Errores comunes**

| Problema | Solución |
|---|---|
| No aparece un lote que está en bodega | Solo ve los lotes ligados a una obra de su localización. Un lote sin obra no aparece. Consulte a un administrador. |

---

## 8. Revisar la conciliación y los movimientos de consumibles

**Cuándo se usa:** para confirmar que los saldos cuadran y para ver qué se recibió, consumió, devolvió o ajustó.

1. En **Consumables**, haga clic en **RECONCILIATION**. También está en **Asset Inventory** › **Operations** › **Reconciliation**.
2. Marque **Mismatches only** para ver solo los lotes con diferencias, y haga clic en **FILTER**.
3. Para ver los movimientos, haga clic en **MOVEMENT REPORT**. Filtre por **Type**, **Material**, **Project** o fechas.

**Resultado esperado:** si todo cuadra, aparece *All visible lots reconcile with their movements.* Si un lote muestra diferencia, avise al gerente de su localización.

![Conciliación](img/supervisor/supervisor-08-reconciliation.png)

---

## 9. Generar y exportar reportes

**Cuándo se usa:** para enviar o archivar el estado del inventario.

1. En la barra lateral, haga clic en **Reports**, o use el botón **REPORTS** del panel.
2. Filtre por **Category**, **Status**, **Warehouse**, **Employee**, **Location** o **Search**, y haga clic en **FILTER**. **CLEAR** quita los filtros.
3. Haga clic en **EXPORT CSV**, **EXPORT EXCEL** o **EXPORT PDF**.

Los listados **Consumables** y **MOVEMENT REPORT** también tienen botones **EXPORT CSV**, **EXPORT EXCEL** y **EXPORT PDF**.

**Resultado esperado:** se descarga el archivo con lo que ve en pantalla, sin costos.

![Reportes](img/supervisor/supervisor-09-reports.png)

---

## 10. Consultar mis propios activos y escanear mi computador

**Cuándo se usa:** para ver los equipos que le entregaron a usted y mantener al día la ficha técnica de su computador o tablet.

1. Abra **Asset Inventory** › **People** y haga clic en **My Assets**.
2. Revise sus activos actuales y anteriores.
3. Si tiene un computador o tablet asignado, en la columna **Technical sheet** aparece **SCAN THIS COMPUTER**. El proceso completo se explica en la guía del empleado, en la tarea "Escanear mi computador".
4. En la ficha de su computador o tablet, la pestaña **SOFTWARE** muestra los programas instalados.
5. Si usa un computador de la empresa que no aparece en la lista, regístrelo con **SCAN A COMPUTER**, en la tarjeta **Computer not in your list?**. Se explica en la guía del empleado, en la tarea "Escanear un computador que no está en mi lista".
6. Si alguien se trasladó un equipo suyo escaneándolo, aparece en **Transferred from you**. Puede disputarlo durante 7 días mientras el equipo siga con esa persona. Se explica en la guía del empleado, en la tarea "Disputar un traslado".

![Mis activos](img/supervisor/supervisor-10-my-assets.png)

---

## Glosario

| Término | Significado |
|---|---|
| Activo | Equipo, mueble, uniforme o vehículo con registro propio en el inventario |
| Entrega (asignación) | Registro de qué empleado tiene un activo y desde cuándo |
| Bodega central (**Central Warehouse**) | Bodega principal de donde salen las entregas |
| **Available** / **Assigned** / **Maintenance** | Disponible / entregado / en reparación |
| Devolución pendiente | Activo que sigue entregado a un empleado que ya no está activo |
| Lote | Cantidad de un material de consumo con un mismo código, bodega y proveedor |
| **On hand** | Saldo actual de un lote |
| Conciliación | Comparación entre el saldo de un lote y la suma de sus movimientos |

## Preguntas frecuentes

**¿Puedo entregar o recibir un equipo?**
No. Pídaselo al gerente de su localización o a un administrador.

**Al entrar a una pantalla aparece "Access denied". ¿Qué hago?**
Esa pantalla es para quienes registran operaciones. Use **GO BACK** para volver a la pantalla anterior, o **ASSET INVENTORY DASHBOARD** o **HOME** para ir al inicio. El menú lateral sigue disponible.

**¿Por qué veo activos disponibles que no son de mi localización?**
Los activos disponibles de la bodega central los ven todos los supervisores y gerentes, porque desde ahí se hacen las entregas.

**¿Por qué no veo costos?**
Los costos solo los ven algunos administradores autorizados.
