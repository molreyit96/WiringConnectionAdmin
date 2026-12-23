# Guía de usuario: Inventario de activos para administradores

Esta guía es para el administrador del inventario de activos. Usted configura bodegas y categorías, da de alta y de baja activos, administra proveedores y materiales, controla los dispositivos de captura de TI y decide quién ve los costos. También puede hacer las entregas y devoluciones de cualquier localización.

La pantalla del sistema está en inglés. En esta guía los nombres de botones, menús y campos aparecen tal como se ven en la pantalla. Los botones se muestran en mayúsculas, por ejemplo **NEW ASSET** o **SAVE**.

## Antes de empezar

- Entre al sistema con su usuario y contraseña. El menú está en la barra lateral, en **Asset Inventory**. Usted ve además el submenú **Setup** (**Warehouses**, **Categories**, **Capture Devices** y, si es súper administrador, **Inventory Codes**) y, dentro de **People**, las opciones **Cost Permissions** y **Providers**.
- Usted trabaja con **todas las localizaciones** y todas las bodegas.
- **Costos:** solo los ve y edita si tiene el permiso de costos (tarea 19). Sin ese permiso, los formularios muestran *Cost fields are restricted to users with asset cost permission.* y los reportes salen sin columnas de costo.

![Panel del administrador](img/administrador/admin-01-dashboard.png)

### Qué no se puede deshacer

| Acción | Qué pasa | Cómo se corrige |
|---|---|---|
| Descontinuar o retirar un activo | El activo sale del inventario disponible. Un activo descontinuado no se puede volver a descontinuar ni pasar a retirado. | Con **MOVE** y tipo **Return**, el activo vuelve a una bodega como disponible. El registro de la baja queda en el historial. |
| Revocar el token de un dispositivo de captura | El agente que lo usa deja de funcionar al instante. El sistema pide confirmación. | Con **Renew token** se emite un token nuevo para el mismo dispositivo |
| Entregas, devoluciones, movimientos y operaciones de consumibles | No se pueden borrar ni editar | Registre una operación nueva que compense |
| Fichas técnicas y cambios de un activo | Cada cambio crea una versión nueva en **HISTORY** | Edite otra vez. Las versiones anteriores se conservan. |

## Índice de tareas

**Configuración**
1. [Configurar bodegas](#1-configurar-bodegas)
2. [Configurar categorías](#2-configurar-categorías)

**Activos**

3. [Registrar un activo](#3-registrar-un-activo)
4. [Editar un activo y agregar una foto](#4-editar-un-activo-y-agregar-una-foto)
5. [Completar la ficha técnica y exportarla en PDF](#5-completar-la-ficha-técnica-y-exportarla-en-pdf)
6. [Trasladar un activo entre bodegas](#6-trasladar-un-activo-entre-bodegas)
7. [Descontinuar o retirar un activo](#7-descontinuar-o-retirar-un-activo)
8. [Revisar el historial y la auditoría de un activo](#8-revisar-el-historial-y-la-auditoría-de-un-activo)

**Entregas**

9. [Entregar, devolver y reasignar activos](#9-entregar-devolver-y-reasignar-activos)
10. [Devolver un activo como descontinuado o retirado](#10-devolver-un-activo-como-descontinuado-o-retirado)

**Uniformes y vehículos**

11. [Registrar uniformes](#11-registrar-uniformes)
12. [Registrar un vehículo y actualizar su hoja](#12-registrar-un-vehículo-y-actualizar-su-hoja)

**Consumibles**

13. [Administrar proveedores](#13-administrar-proveedores)
14. [Administrar materiales de consumo](#14-administrar-materiales-de-consumo)
15. [Operar consumibles](#15-operar-consumibles)

**Captura de TI**

16. [Emitir, renovar y revocar tokens de captura](#16-emitir-renovar-y-revocar-tokens-de-captura)
17. [Revisar los borradores pendientes](#17-revisar-los-borradores-pendientes)
18. [Resolver un escaneo rechazado por serial](#18-resolver-un-escaneo-rechazado-por-serial)

**Costos y reportes**

19. [Otorgar o quitar el permiso de costos](#19-otorgar-o-quitar-el-permiso-de-costos)
20. [Ver y editar costos](#20-ver-y-editar-costos)
21. [Generar y exportar reportes](#21-generar-y-exportar-reportes)

**Escaneo de equipos**

22. [Revisar los equipos escaneados por los empleados](#22-revisar-los-equipos-escaneados-por-los-empleados)
23. [Revisar un aviso de escaneo o resolver una disputa](#23-revisar-un-aviso-de-escaneo-o-resolver-una-disputa)
24. [Completar una ubicación pendiente](#24-completar-una-ubicación-pendiente)
25. [Asignar el número de inventario a un equipo escaneado](#25-asignar-el-número-de-inventario-a-un-equipo-escaneado)
26. [Configurar el código de inventario](#26-configurar-el-código-de-inventario)

---

## 1. Configurar bodegas

**Cuándo se usa:** para crear una bodega nueva, corregir sus datos o dejar de usarla.

1. En la barra lateral, abra **Asset Inventory** › **Setup** y haga clic en **Warehouses**. También puede usar el botón **WAREHOUSES** del panel.
2. Para crear una bodega, haga clic en **NEW WAREHOUSE** y complete:
   - **Code:** código único, por ejemplo `BOD-NORTE`.
   - **Name:** nombre visible.
   - **Warehouse type:** **Central**, **Secondary** o **Discontinued** (bodega de bajas).
   - **Parent:** bodega de la que depende. Es opcional.
   - **Is central:** márquelo solo en la bodega central. Puede haber una sola bodega central activa.
   - **Address:** opcional.
   - **Is active:** déjelo marcado.
3. Haga clic en **SAVE**.
4. Para editar una bodega, use el botón de edición de su fila. Para activarla o desactivarla, use el botón de activar o desactivar de la misma fila.

**Resultado esperado:** aparece **Warehouse created.** o **Warehouse status updated.**

![Bodegas](img/administrador/admin-02-warehouses.png)

![Nueva bodega](img/administrador/admin-03-warehouse-form.png)

**Errores comunes**

| Mensaje | Solución |
|---|---|
| *Warehouse with this Code already exists.* | Use otro código |
| *Move or retire active assets before deactivating this warehouse.* | La bodega todavía tiene activos. Trasládelos (tarea 6) o dé de baja los que correspondan (tarea 7). |

Una bodega inactiva no recibe movimientos nuevos.

---

## 2. Configurar categorías

**Cuándo se usa:** para definir los tipos de activo y qué datos exige cada uno.

1. Abra **Asset Inventory** › **Setup** › **Categories**.
2. Haga clic en **NEW CATEGORY** y complete:
   - **Code:** código único.
   - **Name:** nombre visible.
   - **Kind:** **Computer**, **Tablet**, **Peripheral**, **Furniture**, **Uniform**, **Vehicle** u **Other**. Define qué ficha usa el activo: la ficha técnica es para computadores y tablets, la hoja de vehículo para vehículos y los datos de prenda para uniformes.
   - **Description:** opcional.
   - **Requires serial:** obliga a registrar el número de serie.
   - **Requires inventory number:** obliga a registrar el número de inventario.
   - **Requires technical sheet:** indica que el activo debe tener ficha técnica.
   - **Is active:** déjelo marcado.
3. Haga clic en **SAVE**.

**Resultado esperado:** aparece **Asset category created.** y la categoría queda en la lista.

![Categorías](img/administrador/admin-04-categories.png)

![Nueva categoría](img/administrador/admin-05-category-form.png)

Una categoría desactivada no se puede usar para activos nuevos.

---

## 3. Registrar un activo

**Cuándo se usa:** cuando llega un equipo, mueble u otro activo nuevo. Para uniformes y vehículos use las tareas 11 y 12.

1. En el panel, haga clic en **NEW ASSET**. También puede abrir **Assets** y hacer clic en **NEW ASSET**.
2. Complete:
   - **Category:**
   - **Name:**
   - **Description:**, **Brand:** y **Model:**, que son opcionales.
   - **Serial number:** y **Inventory number:**, si la categoría los exige.
   - **Current warehouse:** debe ser la bodega central.
   - Si tiene el permiso de costos, también **Acquisition cost:**, **Purchase date:**, **Supplier:** y **Replacement cost:**.
3. Haga clic en **SAVE**.

**Resultado esperado:** se abre la ficha del activo con el mensaje **Asset created.** El activo queda **Available** en **Central Warehouse**.

![Formulario de alta](img/administrador/admin-06-new-asset-form.png)

![Activo creado](img/administrador/admin-07-asset-detail.png)

**Errores comunes**

| Mensaje | Solución |
|---|---|
| *Serial number is required for this category.* | Registre el serial |
| *Inventory number is required for this category.* | Registre el número de inventario |
| El serial o el número de inventario ya existe | Cada serial y cada número de inventario debe ser único. Busque el activo existente antes de crear otro. |

---

## 4. Editar un activo y agregar una foto

**Cuándo se usa:** para corregir datos o adjuntar una foto del activo.

1. Abra la ficha del activo y haga clic en **EDIT**.
2. Corrija los campos y haga clic en **SAVE**. Aparece **Asset updated.**
3. Para agregar una foto, haga clic en **ADD PHOTO** en la ficha del activo.
4. En **Image:**, elija el archivo. Si lo necesita, complete **Caption:** y marque **Is primary:** para que sea la foto principal.
5. Haga clic en **UPLOAD**. Aparece **Asset photo added.**

![Agregar foto](img/administrador/admin-08-add-photo.png)

Si marca una foto nueva como principal, la anterior deja de serlo.

**Nota:** si cambia la bodega desde **EDIT**, el activo no puede estar entregado. Para traslados, use la tarea 6.

---

## 5. Completar la ficha técnica y exportarla en PDF

**Cuándo se usa:** para registrar a mano los datos de un computador o tablet cuando no se usa el escaneo.

1. Abra la ficha del computador o tablet y haga clic en la pestaña **TECHNICAL**.
2. Complete los campos: **Hostname**, **Os name**, **Os version**, **Architecture**, **Processor**, **Cores**, **Threads**, **Ram total mb** y **Gpu**.
3. **Disks** y **Mac addresses** se escriben como una lista entre corchetes, por ejemplo:
   - **Disks**: `[{"model": "NVMe SSD", "size_gb": 512}]`
   - **Mac addresses**: `["00-11-22-33-44-66"]`
   Si no hay datos, deje `[]`.
4. Haga clic en **SAVE TECHNICAL SHEET**.
5. Para descargar la ficha, haga clic en **EXPORT PDF**, en la misma pestaña.

**Resultado esperado:** aparece **Technical sheet updated.** y se crea una versión nueva en **HISTORY**.

![Ficha técnica](img/administrador/admin-12-technical-sheet.png)

El botón **GET SYSTEM DATA / UPDATE DATA** muestra el estado del agente de captura de su usuario. Para capturar los datos automáticamente, use el agente de TI (tarea 16) o pida al usuario del equipo que use **Scan this computer** en **My Assets**.

![Ayuda de captura](img/administrador/admin-13-capture-help.png)

**Errores comunes**

| Mensaje | Solución |
|---|---|
| *Enter a valid JSON.* en **Disks** o **Mac addresses** | Escriba la lista con corchetes y comillas, como en el ejemplo del paso 3 |

### Ver el software instalado

**Cuándo se usa:** para revisar qué programas tiene instalados un computador o tablet.

1. Abra la ficha del computador o tablet y haga clic en la pestaña **SOFTWARE**, entre **TECHNICAL** y **HISTORY**.
2. Arriba ve el total de programas y la fecha y el origen de la última captura: **Agent** o **Self scan**.
3. Para buscar un programa, escriba en **Search** el nombre, la versión o el fabricante y haga clic en **FILTER**. **CLEAR** quita la búsqueda.

**Resultado esperado:** la tabla muestra **Name**, **Version**, **Publisher** e **Installed**, de 10 en 10.

![Pestaña de software](img/administrador/admin-36-software.png)

**Reglas:**
- La lista la envían el agente de TI (tarea 16) y el escaneo que el usuario hace desde **My Assets**. No se edita a mano.
- Cada captura reemplaza la lista completa. Si el equipo no pudo leer sus programas, se conserva la lista anterior.
- La pestaña solo la ven los administradores y el empleado que tiene el equipo asignado. Los gerentes y supervisores no la ven en los equipos de su localización.

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| *No software has been captured yet.* | El equipo no se ha capturado desde que el sistema guarda el software | Capture el equipo con un archivo descargado ahora: el agente de TI o **Scan this computer**. Los archivos descargados antes no envían el software. |
| *No programs match "…".* | La búsqueda no encontró programas | Revise lo que escribió o haga clic en **CLEAR** |

---

## 6. Trasladar un activo entre bodegas

**Cuándo se usa:** para mover un activo disponible de una bodega a otra, o para devolverlo a la bodega central.

1. Abra la ficha del activo y haga clic en **MOVE**.
2. En **To warehouse:**, elija la bodega de destino.
3. En **Movement type:**, elija:
   - **Transfer**: traslado entre bodegas.
   - **Return**: regreso a bodega. El activo queda disponible.
4. Complete **Reason:**, que es obligatorio, y **Notes:**, que es opcional.
5. Haga clic en **SAVE**.

**Resultado esperado:** aparece **Warehouse movement recorded.** y la bodega cambia en el encabezado de la ficha.

![Traslado](img/administrador/admin-09-move.png)

**Errores comunes**
- El activo no puede estar entregado: registre primero la devolución.
- La bodega de destino debe ser distinta de la actual.
- Las bodegas de bajas solo aceptan activos descontinuados o retirados (tarea 7).
- Los gerentes de localización solo pueden entregar activos de la bodega central.

---

## 7. Descontinuar o retirar un activo

**Cuándo se usa:** cuando un activo deja de usarse (**Discontinued**) o se da de baja definitiva (**Retired**).

1. Abra la ficha del activo. No debe estar entregado.
2. Haga clic en **DISCONTINUE / RETIRE**.
3. En **To warehouse:**, elija una bodega de bajas.
4. Complete **Reason:** y, si lo necesita, **Notes:**.
5. En **Final status:**, elija **Discontinued** o **Retired**.
6. Haga clic en **SAVE**.

**Resultado esperado:** aparece **Asset status updated.** El encabezado muestra el estado nuevo y la bodega de bajas.

![Descontinuar](img/administrador/admin-11-discontinue.png)

**Esta acción no se puede deshacer de forma directa.** Vea "Qué no se puede deshacer".

**Errores comunes**

| Mensaje | Solución |
|---|---|
| *The asset is already discontinued or retired.* | El activo ya está dado de baja |

---

## 8. Revisar el historial y la auditoría de un activo

**Cuándo se usa:** para saber quién hizo qué cambio, cuándo, y qué intentos fueron rechazados.

1. Abra la ficha del activo.
2. En la pestaña **GENERAL** encontrará:
   - **Assignment history**: entregas.
   - **Warehouse movements**: movimientos de bodega.
   - **Audit**: todas las acciones, con fecha y usuario. Los intentos rechazados aparecen como **Denied**.
3. En la pestaña **HISTORY**, **Version history** muestra cada versión del activo, con los campos que cambiaron y su origen: **Manual**, **Self scan** o el agente.

Cuando una captura trae software, la versión muestra un resumen: total de programas, cuántos se agregaron y se quitaron y sus nombres (hasta 50). Ese resumen solo lo ven quienes pueden ver la pestaña **SOFTWARE**; los demás no ven esa parte, tampoco en el PDF de la ficha técnica.

![Auditoría](img/administrador/admin-25-audit-serial-mismatch.png)

![Versiones](img/administrador/admin-26-history.png)

---

## 9. Entregar, devolver y reasignar activos

**Cuándo se usa:** igual que el gerente de localización, pero para **cualquier** localización y bodega.

**Entregar**
1. Abra la ficha del activo, que debe estar **Available**, y haga clic en **ASSIGN**.
2. Complete **Employee:**, **Location:**, **Assigned at:** y, si lo necesita, **Observations:**. La localización debe ser una del empleado.
3. Haga clic en **SAVE**. Aparece **Asset assigned.**

**Devolver**
1. Abra **Operations** › **Assignments** y use el botón amarillo de la fila, o abra la ficha y haga clic en **RETURN**.
2. Complete **Reason:**, **Returned at:**, **Final status:** y **Destination warehouse:**.
3. Haga clic en **RETURN**. Aparece **Asset returned.**

**Reasignar**
1. En **Assignments**, use el botón azul de la fila.
2. Elija el nuevo **Employee:** y escriba **Reason:**.
3. Haga clic en **SAVE**. Aparece **Asset reassigned.**

**Pending returns**, en **Assignments**, lista los activos que siguen en manos de empleados inactivos.

**Errores comunes**

| Mensaje | Solución |
|---|---|
| *The selected location is not available for this employee.* | Elija una localización del empleado |
| *Complete the inventory number before assigning this asset.* | El activo es un borrador del agente. Complételo (tarea 17). |
| *Only available assets can be assigned.* | El activo no está disponible |

---

## 10. Devolver un activo como descontinuado o retirado

**Cuándo se usa:** cuando un empleado devuelve un activo que ya no sirve.

1. Abra la devolución del activo, como en la tarea 9.
2. Complete **Reason:**.
3. En **Final status:**, elija **Discontinued** o **Retired**.
4. En **Destination warehouse:**, elija una bodega de bajas.
5. Haga clic en **RETURN**.

**Resultado esperado:** aparece **Asset returned.** El activo queda descontinuado o retirado en la bodega de bajas.

![Devolución como descontinuado](img/administrador/admin-10-return-discontinued.png)

**Errores comunes**

| Mensaje | Solución |
|---|---|
| *Discontinued or retired assets must be moved to a discontinued warehouse.* | Elija una bodega de bajas en **Destination warehouse:** |
| *Only discontinued or retired assets can be moved to a discontinued warehouse.* | Eligió una bodega de bajas con estado **Available** o **Maintenance**. Corrija el estado o la bodega. |

Solo los administradores ven las opciones **Discontinued** y **Retired** al devolver.

---

## 11. Registrar uniformes

**Cuándo se usa:** cuando llegan prendas nuevas. Cada prenda se registra por separado.

1. Abra **Inventory** › **Uniforms** y haga clic en **NEW UNIFORM UNIT**.
2. Complete:
   - **Category:** una categoría de uniformes.
   - **Current warehouse:**
   - **Name:**
   - **Uniform code:**, que es obligatorio y único.
   - **Garment type:**, por ejemplo Shirt o Pants.
   - **Size:**
   - **Lot code:**
   - **Color:** y **Notes:**, que son opcionales.
3. Haga clic en **SAVE**.

**Resultado esperado:** se abre la ficha de la prenda con el mensaje **Uniform unit created.**

![Nuevo uniforme](img/administrador/admin-14-new-uniform.png)

La reposición de una prenda entregada se hace desde su ficha, con **REPLACE UNIFORM**. Elija la prenda nueva y escriba el motivo.

---

## 12. Registrar un vehículo y actualizar su hoja

**Cuándo se usa:** cuando llega un vehículo, o para actualizar su kilometraje y sus documentos.

**Registrar**
1. Abra **Inventory** › **Vehicles** y haga clic en **NEW VEHICLE**.
2. Complete los datos del vehículo:
   - **License plate:** y **Vin:**, que son obligatorios y únicos. La placa se guarda en mayúsculas.
   - **Year:**, **Color:**, **Vehicle type:** y **Mileage:**.
   - **Soat number:** y **Soat expiry:**.
   - **Technomechanical number:** y **Technomechanical expiry:**.
   - **Insurance number:** e **Insurance expiry:**.
3. Complete los datos del activo: **Category:** (una categoría de vehículos), **Name:** y, si la categoría lo exige, **Inventory number:**.
4. Haga clic en **SAVE**. Aparece **Vehicle created.**

**Actualizar la hoja**
1. Abra la ficha del vehículo y haga clic en **EDIT VEHICLE SHEET**.
2. Corrija los datos y haga clic en **SAVE**. Aparece **Vehicle sheet updated.**

![Nuevo vehículo](img/administrador/admin-15-new-vehicle.png)

![Hoja del vehículo](img/administrador/admin-16-vehicle-sheet.png)

**Errores comunes**

| Mensaje | Solución |
|---|---|
| *Inventory number is required for this category.* | Registre el número de inventario |
| *Mileage cannot be lower than the current mileage.* | El kilometraje nunca puede bajar. Revise el valor. |

Las fechas de vencimiento alimentan la columna **Documents** y el filtro **Documents due** del listado de vehículos.

---

## 13. Administrar proveedores

**Cuándo se usa:** para registrar a quién se le compra el material de consumo.

1. Abra **Asset Inventory** › **People** › **Providers**.
2. Haga clic en **NEW PROVIDER** y complete:
   - **Code:** y **Name:**, que son obligatorios.
   - **Tax id:**, **Contact name:**, **Phone:** y **Email:**, que son opcionales.
   - **Vendor:** o **Subcontractor:**, para enlazarlo con el catálogo de compras. Es opcional.
3. Haga clic en **SAVE**. Aparece **Provider created.**

Para editarlo o desactivarlo, use los botones de su fila.

![Proveedores](img/administrador/admin-17-providers.png)

![Nuevo proveedor](img/administrador/admin-18-provider-form.png)

---

## 14. Administrar materiales de consumo

**Cuándo se usa:** para definir los materiales que se controlan por lote, como cable, guantes o arneses.

1. Abra **Inventory** › **Consumable Materials** y haga clic en **NEW MATERIAL**.
2. Complete:
   - **Code:** y **Name:**
   - **Description:**, que es opcional.
   - **Unit of measure:**, por ejemplo m, pair o unit.
   - **Ownership:**: **Company** si el material es de la empresa, o **Third party** si es de un tercero.
   - **Minimum stock:**, el saldo mínimo. Por debajo de este valor, el lote se marca **Low**.
3. Haga clic en **SAVE**. Aparece **Consumable material created.**

![Nuevo material](img/administrador/admin-19-material-form.png)

---

## 15. Operar consumibles

**Cuándo se usa:** para recibir, consumir, devolver y ajustar material, en cualquier obra o bodega.

Los pasos son los mismos que en la guía del gerente de localización:

| Operación | Dónde |
|---|---|
| Recibir | **Consumables** › **RECEIVE** |
| Consumir, devolver o ajustar | Ficha del lote › **CONSUME**, **RETURN** o **ADJUST** |
| Conciliación | **RECONCILIATION** |
| Movimientos | **MOVEMENT REPORT** |

Diferencias para el administrador:
- **Project / work order:** es opcional al recibir. Un lote sin obra **no lo ven** los gerentes ni los supervisores de localización.
- Con el permiso de costos, al recibir se puede registrar el costo unitario del lote.
- Una devolución no puede superar lo consumido de ese lote en esa obra, menos lo ya devuelto. Si no elige obra y el lote no tiene obra, el tope es lo consumido del lote completo.

**Resultado esperado:** al recibir aparece **Consumable stock received.**

---

## 16. Emitir, renovar y revocar tokens de captura

**Cuándo se usa:** para que un técnico de TI capture la ficha técnica de muchos computadores con el agente `capture-agent.cmd`.

**Emitir un token**
1. Abra **Asset Inventory** › **Setup** › **Capture Devices**.
2. En **New device token**, complete:
   - **Employee:** el técnico.
   - **Device name:** un nombre descriptivo.
   - **Device identifier:** un identificador único.
   - **Token expires in:** 7, 30 o 90 días, o Never. Por defecto, 30 días.
3. Haga clic en **ISSUE TOKEN**.
4. Copie el token con **COPY** y entrégueselo al técnico por un medio seguro. **Solo se muestra una vez.** Debajo aparece *Token copied to the clipboard.* Si en cambio aparece un aviso en rojo, el token queda seleccionado: cópielo con Ctrl+C.

![Dispositivos de captura](img/administrador/admin-20-capture-devices.png)

![Token emitido](img/administrador/admin-21-token-issued.png)

**Descargar el agente**
- Haga clic en **DOWNLOAD CAPTURE-AGENT.CMD**. El archivo no lleva el token dentro, así que puede guardarse en una memoria USB y usarse en varios equipos.
- En cada computador, el técnico ejecuta el archivo, pega el token y escribe el ID del activo. Si deja el ID vacío, el sistema busca el activo por número de serie. Un computador que no está registrado se crea como borrador (tarea 17).

**Renovar un token** (vencido o revocado)
1. En la fila del dispositivo, elija el nuevo vencimiento en la lista y haga clic en el botón de renovar (flechas circulares).
2. Copie el token nuevo, que se muestra una sola vez. Aparece *Capture device token renewed. Copy it now; it will not be shown again.*

![Token renovado](img/administrador/admin-24-token-renewed.png)

**Revocar un token**
1. En la fila del dispositivo, haga clic en el botón rojo de revocar.
2. Confirme en la ventana del navegador. Aparece **Capture device token revoked.**

**El token revocado deja de funcionar de inmediato.** La columna **Expires** muestra el vencimiento, y la columna **Status** muestra **Active** o **Revoked**.

---

## 17. Revisar los borradores pendientes

**Cuándo se usa:** cuando el agente de captura encuentra un computador que no estaba registrado y lo crea como borrador.

1. En **Capture Devices**, haga clic en el aviso *N draft(s) pending review*.
   También puede abrir **Assets** y elegir **Review** › **Pending review**.
2. Abra el borrador. Junto al estado dice **Pending review** y *Created without an inventory number. Complete it before assigning the asset.*
3. Haga clic en **EDIT**. Revise el nombre, la categoría y la bodega, y registre el **Inventory number:**.
4. Haga clic en **SAVE**.

**Resultado esperado:** aparece **Asset updated.** y desaparece la etiqueta **Pending review**. Desde ese momento el activo se puede entregar.

![Borradores pendientes](img/administrador/admin-22-pending-review.png)

![Completar borrador](img/administrador/admin-23-complete-draft.png)

Si el borrador fue un error, dé de baja el activo (tarea 7). Así deja de contar como pendiente.

---

## 18. Resolver un escaneo rechazado por serial

**Cuándo se usa:** cuando un empleado le informa que su escaneo fue rechazado porque el serial no coincide.

1. Abra la ficha del activo del empleado.
2. En la pestaña **GENERAL**, en **Audit**, busque la entrada **Denied**. Muestra el serial que informó el equipo y el serial registrado.
3. Verifique el serial del equipo físico en su etiqueta.
4. Según lo que encuentre:
   - Si el serial registrado está mal, corríjalo con **EDIT** y pida al empleado que vuelva a escanear.
   - Si el empleado escaneó otro equipo, pídale que lo haga desde el computador asignado.
5. Si el mensaje dice que el activo no tiene serial registrado, regístrelo con **EDIT**.

![Auditoría con rechazo](img/administrador/admin-25-audit-serial-mismatch.png)

---

## 19. Otorgar o quitar el permiso de costos

**Cuándo se usa:** para autorizar a un administrador a ver y editar costos de activos y consumibles.

1. Abra **Asset Inventory** › **People** › **Cost Permissions**.
2. Busque al administrador. La columna **Asset cost permission** indica si tiene el permiso (**Allowed**).
3. Haga clic en el botón de la fila para otorgar o quitar el permiso.

**Resultado esperado:** aparece **Asset cost permission updated.**

![Permisos de costo](img/administrador/admin-27-cost-permissions.png)

**Importante:** solo puede otorgar o quitar este permiso si es superadministrador o si ya tiene el permiso de costos. Nadie puede cambiar su propio permiso: en su fila, y en todas si usted no puede otorgarlo, la última columna muestra **—** en lugar del botón.

---

## 20. Ver y editar costos

**Cuándo se usa:** si tiene el permiso de costos, para registrar el costo de un activo.

1. Abra la ficha del activo y haga clic en **EDIT**.
2. Complete **Acquisition cost:**, **Purchase date:**, **Supplier:** y **Replacement cost:**. Los costos no pueden ser negativos.
3. Haga clic en **SAVE**.

**Resultado esperado:** la ficha muestra el bloque **Cost**, con **Acquisition cost** y **Replacement cost**. Los reportes incluyen esas columnas.

![Campos de costo](img/administrador/admin-28-cost-fields.png)

Los costos no se ven en pantallas ni en archivos exportados por usuarios sin el permiso.

---

## 21. Generar y exportar reportes

1. Haga clic en **Reports** en la barra lateral, o en **REPORTS** en el panel.
2. Filtre por **Category**, **Status**, **Warehouse**, **Employee**, **Location** o **Search**, y haga clic en **FILTER**.
3. Haga clic en **EXPORT CSV**, **EXPORT EXCEL** o **EXPORT PDF**.

Con el permiso de costos, el reporte agrega **Acquisition cost** y **Replacement cost**. La exportación CSV agrega además **Purchase date** y **Supplier**.

Los consumibles tienen sus propias exportaciones en **Consumables** y **MOVEMENT REPORT**.

---

## 22. Revisar los equipos escaneados por los empleados

**Cuándo se usa:** cuando un empleado registra o se traslada un computador con **SCAN A COMPUTER** desde **My Assets** (ver la guía del empleado, tarea 5).

El panel muestra hasta tres avisos, cada uno con su enlace:

| Aviso | Enlace | Qué hacer |
|---|---|---|
| *N captured assets need review: assets created by the capture agent or by scan still need an inventory number.* | **Review drafts** | Asignar el número de inventario (tarea 25) |
| *N assets with scan alerts…* | **Review scan alerts** | Revisar el estado del equipo o resolver la disputa (tarea 23) |
| *N assets assigned by scan without a location…* | **Set locations** | Completar la ubicación (tarea 24) |

También puede abrir **Assets** y elegir en **Review** la opción **Pending review**, **Scan alerts** o **Pending location**. Los dos últimos filtros solo los ven los administradores.

![Filtro de avisos de escaneo](img/administrador/admin-29-scan-alerts.png)

Además, el sistema le envía un correo cuando un escaneo asigna un equipo retirado, descontinuado o en mantenimiento, y cuando alguien disputa un traslado.

---

## 23. Revisar un aviso de escaneo o resolver una disputa

**Equipo dado de baja o en mantenimiento asignado por escaneo**

1. Abra la ficha desde **Review** › **Scan alerts**. Arriba aparece *Scan alert: this computer was … when it was assigned by scan.*
2. Revise el equipo. Si debe seguir dado de baja, recíbalo con la devolución (tarea 9 o 10).
3. Haga clic en **MARK REVIEWED**.

**Resultado esperado:** aparece *Scan alert marked as reviewed.* y el equipo sale del filtro.

**Disputa de un traslado**

1. Abra la ficha desde **Review** › **Scan alerts**. Arriba aparece *… disputed the transfer to …* Haga clic en **RESOLVE DISPUTE**.

![Disputa en la ficha](img/administrador/admin-30-dispute-banner.png)
2. Revise **From**, **To**, **Transferred**, **Disputed** y **Reason**.
3. Si quiere, escriba una nota en **Note (optional)**. La reciben las dos personas.
4. Haga clic en una de las opciones:
   - **CONFIRM TRANSFER**: el equipo se queda con quien lo escaneó.
   - **REVERT TRANSFER**: el equipo vuelve a la persona anterior, en su localización anterior.
   - **CLOSE DISPUTE**: es la única opción cuando el equipo ya no está con quien lo escaneó (por ejemplo, porque se reasignó a mano). Cierra la disputa sin cambiar la asignación.

![Resolver la disputa](img/administrador/admin-31-resolve-dispute.png)

**Resultado esperado:** aparece *Transfer confirmed. The computer stays with …*, *Transfer reverted. The computer is assigned again to …* o *Dispute closed. The computer changed hands after the transfer.* Las dos personas reciben un correo con el resultado y la disputa sale del filtro.

![Traslado revertido](img/administrador/admin-32-transfer-reverted.png)

![Cerrar la disputa de un equipo que cambió de manos](img/administrador/admin-34-close-dispute.png)

![Disputa cerrada](img/administrador/admin-35-dispute-closed.png)

**Reglas:**
- Mientras la disputa esté abierta, nadie puede trasladarse el equipo escaneándolo. Quien lo tiene sí puede escanearlo para actualizar la ficha técnica.
- Un traslado cuyo equipo ya cambió de manos no se puede disputar.

**Errores comunes**

| Mensaje | Causa | Solución |
|---|---|---|
| *This computer changed hands after the transfer. Close the dispute instead.* | El equipo cambió de manos mientras revisaba la disputa | Vuelva a abrir **RESOLVE DISPUTE** y use **CLOSE DISPUTE** |
| *The previous holder is no longer active. Reassign the computer manually.* | La persona anterior ya no está activa | Haga la entrega a mano (tarea 9) |

---

## 24. Completar una ubicación pendiente

**Cuándo se usa:** cuando el empleado que escaneó el equipo no tiene localización en su perfil. Mientras tanto, ningún gerente ni supervisor ve el equipo.

1. Abra la ficha desde **Review** › **Pending location**.
2. En **Active assignment** aparece **Pending location**. Elija la localización y haga clic en **SET**.

**Resultado esperado:** aparece *Location set to …* y el equipo pasa a verse en esa localización.

---

## 25. Asignar el número de inventario a un equipo escaneado

**Cuándo se usa:** cuando un equipo tiene la etiqueta **Pending review**. En la ficha dice *Assigned by scan without an inventory number. Assign one to clear the review.*

1. Abra la ficha desde **Review** › **Pending review**.
2. En **Inventory number**:
   - Si el código se genera solo, haga clic en **GENERATE INVENTORY NUMBER**.
   - Si no, escriba el número y haga clic en **ASSIGN**.

**Resultado esperado:** aparece *Inventory number … assigned.* y desaparece **Pending review**. El cambio queda en **HISTORY**.

**Reglas:**
- El número debe ser único. El código generado salta los números que ya usa otro activo.
- Un equipo que ya tiene número no muestra esta opción; para cambiarlo, use **EDIT** (tarea 4).
- Los gerentes de localización también pueden hacerlo, pero solo con equipos asignados en su localización.

---

## 26. Configurar el código de inventario

**Quién puede:** solo un súper administrador. Los demás administradores no ven la opción.

1. En **Setup**, haga clic en **Inventory Codes**.
2. Complete los campos:
   - **Generate inventory numbers automatically**: márquelo para que el sistema genere el código; sin marcar, se digita a mano.
   - **Prefix**: opcional, por ejemplo `WC-`.
   - **Number length**: cantidad de dígitos del consecutivo, de 1 a 12, con ceros a la izquierda.
   - **Next number**: número del próximo código.
3. Haga clic en **SAVE**.

**Resultado esperado:** aparece *Inventory code settings saved.* En **Current settings**, **Next code** muestra el próximo código, por ejemplo `WC-00001`, y **Pending review** cuántos equipos esperan número.

![Configuración del código de inventario](img/administrador/admin-33-inventory-code-settings.png)

---

## Glosario

| Término | Significado |
|---|---|
| Bodega central | Única bodega desde la que los gerentes de localización pueden entregar activos |
| Bodega de bajas (**Discontinued**) | Bodega que solo recibe activos descontinuados o retirados |
| **Discontinued** / **Retired** | Fuera de uso / baja definitiva |
| Borrador (**Pending review**) | Activo creado por el agente de captura o por el escaneo de un empleado, que espera su número de inventario |
| Traslado por escaneo | Paso de un computador a quien lo escanea, después de confirmarlo. Quien lo tenía puede disputarlo durante 7 días. |
| Ubicación pendiente (**Pending location**) | Asignación hecha por escaneo a un empleado sin localización |
| Token de captura | Clave que usa el agente de TI para enviar fichas técnicas. Se muestra una sola vez. |
| Auditoría | Registro de cada acción y cada intento rechazado, con fecha y usuario |
| Versión | Copia de los datos del activo después de cada cambio |
| Permiso de costos | Autorización para ver y editar costos |

## Preguntas frecuentes

**¿Por qué un gerente de localización no puede entregar un activo que yo veo disponible?**
Porque no está en la bodega central. Trasládelo con **MOVE** (tarea 6).

**¿Por qué un gerente o supervisor no ve un lote de consumibles?**
Porque el lote no tiene obra, o la obra es de otra localización.

**¿Puedo recuperar un activo descontinuado por error?**
Sí. Use **MOVE** con el tipo **Return** hacia una bodega normal. El registro de la baja queda en el historial.

**El técnico perdió el token. ¿Qué hago?**
Revoque el token y renuévelo (tarea 16). El token anterior deja de funcionar.

**¿Qué ve un usuario de solo consulta?**
Puede consultar el inventario, pero no registrar nada. Puede ver y exportar **Reports**, siempre sin costos. Su menú no muestra **Setup**, **Consumable Materials**, **Cost Permissions** ni **Providers**.
