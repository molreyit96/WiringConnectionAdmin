# Guía de usuario: Mis activos (empleados)

Esta guía es para todo empleado que tiene equipos, uniformes o vehículos de la empresa a su cargo. Explica cómo consultar lo que tiene asignado y cómo actualizar la ficha técnica de su computador.

La pantalla del sistema está en inglés. En esta guía los nombres de botones, menús y campos aparecen tal como se ven en la pantalla. Los botones se muestran en mayúsculas, por ejemplo **SCAN THIS COMPUTER**.

## Antes de empezar

- Entre al sistema con su usuario y contraseña. El menú está en la barra lateral izquierda, en **Asset Inventory**.
- Usted ve solo los activos que tiene asignados. No ve costos, proveedores ni los activos de otras personas.
- Usted no puede registrar entregas ni devoluciones. Las hace el gerente de su localización o un administrador.

### Qué se puede deshacer

| Acción | ¿Se puede deshacer? |
|---|---|
| Pedir el archivo de escaneo | Sí: con **CANCEL SCAN**, mientras no lo haya ejecutado |
| Ejecutar el escaneo | No. Los datos técnicos quedan registrados y se guarda una versión en el historial del equipo. |

## Índice de tareas

1. [Consultar mis activos](#1-consultar-mis-activos)
2. [Ver el detalle de un activo asignado](#2-ver-el-detalle-de-un-activo-asignado)
3. [Escanear mi computador](#3-escanear-mi-computador)
4. [Cancelar un escaneo pendiente](#4-cancelar-un-escaneo-pendiente)
5. [Qué hacer si un dato es incorrecto o falta un activo](#5-qué-hacer-si-un-dato-es-incorrecto-o-falta-un-activo)

---

## 1. Consultar mis activos

**Cuándo se usa:** para revisar qué equipos, uniformes o vehículos tiene a su cargo, y cuáles devolvió.

1. En la barra lateral, abra **Asset Inventory** › **People** y haga clic en **My Assets**.
2. Revise la tabla:
   - **Asset**: nombre del activo.
   - **Category**: tipo de activo.
   - **Delivered**: fecha de entrega.
   - **Location**: localización de la entrega.
   - **Returned**: fecha de devolución, o "—" si todavía lo tiene.
   - **Status**: **Assigned** si lo tiene ahora; **Closed** si ya lo devolvió.
   - **Technical sheet**: escaneo de la ficha técnica, solo en computadores y tablets.

**Resultado esperado:** ve sus activos actuales y anteriores. Si no tiene ninguno, aparece *You have no assigned assets.*

![Mis activos](img/empleado/empleado-01-my-assets.png)

---

## 2. Ver el detalle de un activo asignado

**Cuándo se usa:** para ver el serial, la categoría o la ficha técnica de un activo que tiene asignado.

1. En la barra lateral, abra **Asset Inventory** › **Inventory** y haga clic en **Assets**. También están **Uniforms** y **Vehicles**.
2. Haga clic en el nombre del activo.

**Resultado esperado:** solo aparecen los activos que tiene asignados ahora. La ficha muestra:
- la pestaña **GENERAL**, con los datos del activo;
- la pestaña **TECHNICAL**, con los datos técnicos (solo en computadores y tablets);
- la pestaña **SOFTWARE**, con los programas instalados (solo en computadores y tablets). Puede buscar por nombre, versión o fabricante. Deja de verla cuando devuelve el equipo;
- la pestaña **HISTORY**, con el historial de cambios.

![Mis activos en el listado](img/empleado/empleado-07-asset-list.png)

---

## 3. Escanear mi computador

**Cuándo se usa:** cuando el área de TI o un administrador le pide actualizar la ficha técnica de su computador o tablet: sistema operativo, procesador, memoria, discos, red y programas instalados.

**Requisitos:**
- Estar usando el computador que va a escanear.
- Que el computador tenga Windows 10 u 11.
- Que el computador esté asignado a usted.

1. **En el computador que va a escanear**, abra **My Assets**.
2. En la fila de ese computador, haga clic en **SCAN THIS COMPUTER**.
3. Se descarga un archivo con un nombre como `scan-27.cmd`, y el botón cambia a **WAITING FOR SCAN…**.
   Si el navegador advierte que el archivo no se descarga con frecuencia, elija **Conservar**.
4. Abra el archivo descargado.
   Si Windows muestra "Windows protegió su PC", haga clic en **Más información** y luego en **Ejecutar de todas formas**.
5. Se abre una ventana negra que muestra el serial, el nombre del equipo y el resultado. Ciérrela con cualquier tecla.
6. Vuelva a **My Assets** y espere. La página revisa el resultado sola cada pocos segundos. Si la recarga o vuelve más tarde, la espera continúa mientras el archivo siga vigente.

![Esperando el escaneo](img/empleado/empleado-02-waiting-scan.png)

**Resultado esperado:** aparece la ventana **Scan completed** con el número de campos actualizados, por ejemplo *10 fields updated in the technical sheet.* A los 10 segundos se abre la ficha del equipo en la pestaña **TECHNICAL**.
- **View details** abre la ficha de inmediato.
- **Stay here** cancela el cambio de página.

![Escaneo completado](img/empleado/empleado-05-scan-completed.png)

![Ficha técnica actualizada](img/empleado/empleado-06-technical-sheet.png)

**Reglas:**
- El archivo sirve **una sola vez** y vence a los **30 minutos**.
- Solo puede haber un escaneo pendiente por equipo.
- Puede pedir hasta 10 escaneos por hora.
- El escaneo solo actualiza la ficha técnica y la lista de programas instalados. No cambia el número de inventario, el serial registrado ni la asignación, y no borra datos que el equipo no informe.

**Errores comunes**

Si el escaneo se rechaza, aparece la ventana **Scan rejected** con el motivo. Ciérrela con **CLOSE**. El motivo también queda escrito en rojo debajo del botón.

![Escaneo rechazado](img/empleado/empleado-03-scan-rejected.png)

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| **Scan rejected** con *The serial number of this computer does not match this asset.* y los valores *This computer* y *Registered* | Ejecutó el archivo en otro computador, o el serial registrado es incorrecto | Ejecute el archivo en el computador asignado. Si ese es el correcto, envíe los dos seriales a un administrador. |
| *This computer reports a generic serial number…* | El fabricante no grabó un serial real | Informe a un administrador |
| *This asset has no registered serial number…* | El activo no tiene serial registrado | Pida a un administrador que registre el serial |
| *A scan is already waiting for this computer…* | Ya hay un archivo pendiente | Ejecute ese archivo, o haga clic en **CANCEL SCAN** y pida otro |
| *This file was already used. Request a new scan from My Assets.* (en la ventana negra) | Ejecutó dos veces el mismo archivo | Haga clic en **SCAN THIS COMPUTER** y use el archivo nuevo |
| *This scan was cancelled in My Assets…* (en la ventana negra) | Ejecutó un archivo que había cancelado | Use el archivo más reciente |
| **Scan file expired** o *The scan link has expired…* | Pasaron más de 30 minutos | Haga clic en **SCAN THIS COMPUTER** de nuevo |
| *You can request up to 10 scans per hour…* | Llegó al límite | Espere e intente más tarde |
| *This computer is no longer assigned to you…* | La asignación se cerró antes del escaneo | Consulte con un administrador |
| No aparece **SCAN THIS COMPUTER** | El activo no es un computador ni una tablet, o no está asignado a usted | Consulte con el gerente de su localización |

---

## 4. Cancelar un escaneo pendiente

**Cuándo se usa:** si descargó el archivo en el computador equivocado, lo perdió o quiere empezar de nuevo.

1. Abra **My Assets**.
2. En la fila del computador, haga clic en **CANCEL SCAN**.

**Resultado esperado:** aparece *Scan cancelled. You can request a new scan.* y vuelve a estar disponible **SCAN THIS COMPUTER**. El archivo cancelado ya no funciona: si lo ejecuta, la ventana negra lo indica.

![Cancelar escaneo](img/empleado/empleado-04-cancel-scan.png)

---

## 5. Qué hacer si un dato es incorrecto o falta un activo

| Situación | Qué hacer |
|---|---|
| Tengo un equipo que no aparece en **My Assets** | Avise al gerente de su localización para que registre la entrega |
| Aparece un activo que ya devolví | Avise al gerente de su localización para que registre la devolución |
| El serial o el nombre del equipo son incorrectos | Avise a un administrador del inventario |

---

## Glosario

| Término | Significado |
|---|---|
| Activo | Equipo, mueble, uniforme o vehículo de la empresa con registro propio |
| Asignación | Registro de que un activo está a su cargo desde una fecha |
| Ficha técnica | Datos del computador: sistema operativo, procesador, memoria, discos y red |
| Escaneo | Lectura automática de la ficha técnica con el archivo que descarga desde **My Assets** |
| Serial | Número de serie que el fabricante graba en el equipo |

## Preguntas frecuentes

**¿El escaneo instala algo en mi computador?**
No. El archivo solo lee los datos técnicos del equipo, los envía una vez y se cierra.

**¿Quién ve los programas instalados en mi computador?**
Usted, mientras tenga el equipo asignado, y los administradores. Su gerente y su supervisor no los ven.

**¿Puedo escanear el computador de un compañero?**
No. Solo puede escanear los equipos asignados a usted, y desde el mismo equipo.

**¿Por qué el navegador o Windows advierte sobre el archivo?**
Porque es un archivo que se ejecuta y no se descarga con frecuencia. Si lo descargó usted desde **My Assets**, puede continuar como se indica en la tarea 3.

**Tengo un usuario de solo consulta. ¿Qué puedo hacer?**
Puede abrir el panel, los listados y las fichas del inventario para consultarlos, pero no puede registrar ni modificar nada. El menú solo le muestra las pantallas que puede abrir. En **Reports** puede consultar y exportar el reporte de activos, siempre sin costos; **Setup** no aparece. **My Assets** y el escaneo funcionan igual que para cualquier empleado.

**Al entrar a una pantalla aparece "Access denied". ¿Qué hago?**
Esa pantalla no está disponible para su perfil. Use **GO BACK** para volver a la pantalla anterior, o **ASSET INVENTORY DASHBOARD** o **HOME** para ir al inicio. El menú lateral sigue disponible.
