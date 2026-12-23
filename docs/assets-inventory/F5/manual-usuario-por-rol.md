# Manual breve por rol (UAT)

Módulo: Inventario de Activos (`/assets/`). Interfaz en inglés, como el resto del panel.

## Acceso general

- Iniciar sesión con usuario activo.
- `My Assets` (`/assets/my-assets/`): todo empleado activo puede ver sus activos asignados.
- Usuarios sin permiso para operar inventario reciben 403 o no ven acciones.
- Costos solo visibles para admin/superadmin activo con `is_asset_cost_manager=True` y no read-only.

## 1. Super Admin / Admin

Permisos: gestionar categorías, bodegas, activos, uniformes, vehículos, consumibles, proveedores, reportes, asignaciones y dispositivos de captura. Costo solo si tiene `is_asset_cost_manager=True`.

Flujos principales:

- **Categorías/Bodegas**: crear/editar/activar-desactivar desde Dashboard. Las bodegas inactivas no reciben movimientos nuevos.
- **Activos**: `New Asset` → completar categoría, bodega central, serial/inventario según reglas. Agregar foto; registrar movimiento a bodega cuando aplique.
- **Ficha técnica**: en equipos con detalle técnico, completar/actualizar ficha; revisar historial/versiones y descargar PDF técnico.
- **Asignación**: desde el activo, `Assign` a empleado activo y localización exacta; para devolver usar `Return`.
- **Descontinuar/retirar**: mover a bodega de descontinuados con motivo y estado final.
- **Uniformes/Vehículos**: crear unidad o vehículo, asignar, devolver; en uniformes usar `Replace` para reposición con motivo.
- **Consumibles**: crear material/proveedor, registrar recepción, consumo, devolución y ajuste; revisar conciliación y reportes/exportes PDF/Excel.
- **Dispositivos de captura**: crear dispositivo eligiendo el vencimiento del token (7, 30 o 90 días, o Never; por defecto 30), copiar token mostrado una sola vez, revocar cuando corresponda. La columna **Expires** muestra el vencimiento y la etiqueta **Expired** los tokens vencidos; un token vencido no captura: usar **Renew token** en esa fila (eligiendo el nuevo vencimiento) y copiar el token nuevo, que se muestra una sola vez. Sirve también para reactivar un dispositivo revocado.
- **Serial no coincidente en un autoescaneo (P-16)**: el rechazo queda en la auditoría del activo con el código `serial_mismatch` y ambos seriales. Verificar el serial del equipo físico (etiqueta o `(Get-CimInstance Win32_BIOS).SerialNumber`) y, si el registrado es incorrecto, corregirlo en la ficha del activo antes de que el usuario vuelva a escanear. Con el código `serial_missing`, registrar el serial del equipo en la ficha del activo.
- **Cost managers**: asignar/quitar flag de costo solo a empleados autorizados.
- **Escaneo de equipos (P-17)**: el dashboard avisa de equipos sin número (**Review drafts**), con aviso de escaneo o disputa (**Review scan alerts**) y sin localización (**Set locations**); en **Assets** › **Review** están los filtros **Pending review**, **Scan alerts** y **Pending location**. En la ficha: **Mark reviewed** quita el aviso de un equipo dado de baja o en mantenimiento asignado por escaneo; **Resolve dispute** abre la pantalla para **Confirm transfer** o **Revert transfer** con nota opcional; **Set** completa la ubicación pendiente; **Generate inventory number** o el campo con **Assign** ponen el número y quitan **Pending review**.
- **Código de inventario (solo Super Admin)**: en **Setup** › **Inventory Codes**, elegir si se genera solo, el prefijo, el largo y el siguiente número.

## 2. Manager

Permisos: ver y operar dentro de su localización exacta. Puede asignar/desasignar/reasignar y operar consumibles; no administra catálogos ni costos.

- Ver activos y asignaciones de su localización.
- Asignar activos disponibles solo dentro de su localización.
- Registrar consumibles/movimientos para proyectos/activos dentro de su alcance.
- Asignar el número de inventario a equipos con **Pending review** asignados en su localización (P-17).
- No debe ver ni ejecutar acciones de costo, catálogos globales ni localizaciones ajenas.

## 3. Supervisor

Permisos: solo lectura de activos, asignaciones, uniformes, vehículos y consumibles.

- Consultar listados, fichas, historial y reportes visibles.
- No crear, editar, mover, asignar ni registrar consumos/ajustes.

## 4. Usuario final (empleado)

Permisos: solo `My Assets`.

- Entrar a `My Assets` y verificar activos/uniformes asignados.
- No ver costos, proveedores, inventario global ni activos de otros empleados.

### Escanear mi computador (P-15)

Disponible en la versión de escritorio, en la columna **Technical sheet** de `My Assets`, para los computadores y tablets asignados al usuario. Requiere Windows 10 u 11.

1. Abrir `My Assets` **en el computador que se va a escanear** y presionar **Scan this computer** en la fila de ese equipo.
2. Se descarga `scan-<id>.cmd` y el botón cambia a **Waiting for scan…**. Si el navegador advierte que el archivo no se descarga con frecuencia, elegir **Conservar**.
3. Abrir el archivo descargado. Si Windows muestra "Windows protegió su PC", elegir **Más información** y luego **Ejecutar de todas formas**. Se abre una consola que muestra el serial, el nombre del equipo y el resultado; se cierra con cualquier tecla.
4. Esperar en `My Assets`: la página revisa el resultado sola cada pocos segundos. Si se recarga o se vuelve más tarde, la espera continúa mientras el archivo siga vigente.
5. Si el escaneo se acepta, aparece **Scan completed** con el número de campos actualizados. A los 10 segundos se abre el detalle del activo en la pestaña **Technical**; **View details** lo abre de inmediato y **Stay here** cancela el cambio de página.
6. Si se rechaza, aparece una ventana con el motivo y qué hacer. Se cierra con **Close**.

Reglas:

- El archivo sirve **una sola vez** y vence a los **30 minutos**.
- Solo puede haber un escaneo pendiente por equipo. Para descargar otro archivo, primero presionar **Cancel scan**. Un archivo cancelado ya no funciona.
- Se pueden pedir hasta 10 escaneos por hora.
- El escaneo solo actualiza la ficha técnica (sistema operativo, procesador, memoria, discos, red). No cambia el número de inventario, el serial registrado, el costo ni la asignación, y no borra datos que el equipo no reporte.

Mensajes y qué hacer:

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| Ventana **Scan rejected** con *This computer* y *Registered* distintos (P-16) | El serial del equipo no coincide con el registrado para el activo | Ejecutar el archivo en el equipo asignado. Si es el correcto, enviar ambos seriales a un administrador para que revise el registro |
| *This computer reports a generic serial number…* | El fabricante no grabó un serial real (por ejemplo "To be filled by O.E.M.") | Informar a un administrador |
| *This asset has no registered serial number…* | El activo no tiene serial registrado y no se puede verificar | Pedir a un administrador que registre el serial |
| *A scan is already waiting for this computer…* | Ya hay un archivo pendiente | Ejecutar ese archivo, o presionar **Cancel scan** y pedir otro |
| *This file was already used…* (en la consola) | Se ejecutó dos veces el mismo archivo | Presionar **Scan this computer** y usar el archivo nuevo |
| *This scan was cancelled in My Assets…* (en la consola) | Se ejecutó un archivo después de cancelarlo | Usar el archivo más reciente |
| **Scan file expired** / *The scan link has expired…* | Pasaron más de 30 minutos | Presionar **Scan this computer** de nuevo |
| *You can request up to 10 scans per hour…* | Se alcanzó el límite | Esperar e intentarlo más tarde |
| *This computer is no longer assigned to you…* | La asignación se cerró antes del escaneo | Consultar con un administrador |

### Escanear un computador que no está en la lista (P-17)

1. En `My Assets`, tarjeta **Computer not in your list?**, presionar **Scan a computer**, marcar *By scanning, you confirm that this computer is company property.* y **Download scan file**.
2. Ejecutar `register-scan.cmd` en ese computador (Windows 10/11, no en una máquina virtual).
3. Según el serial, el equipo queda registrado y asignado (**Computer registered**, con **Pending review** hasta que tenga número), asignado (**Computer assigned to you**) o con la ficha actualizada si ya era suyo. Si es de otra persona, la tarjeta muestra su nombre con **Decline** y **Confirm transfer**; sin confirmar no cambia nada y la confirmación vence con el archivo (30 minutos).
4. Quien tenía el equipo recibe un correo y lo ve en **Transferred from you**, con **Dispute transfer** durante 7 días. Un administrador resuelve la disputa.
5. Máximo 3 computadores o tablets asignados por persona; se rechazan máquinas virtuales y seriales genéricos.

## 5. Read-only / RRHH

Permisos: lectura de inventario según perfil; no operaciones de escritura.

- Revisar fichas, asignaciones e historial.
- Validar que botones de alta/edición/movimiento no estén disponibles.

## 6. Agente de captura

- Endpoint: `POST /assets/api/capture/` con token de dispositivo activo.
- Usar token emitido por `Capture devices`; un token revocado debe responder 401/403.
- Script listo para TI: en `Capture devices`, botón **Download capture-agent.cmd**. El archivo no lleva el token dentro; se puede guardar en una memoria USB y usar en varios equipos.
- En cada computador: ejecutar `capture-agent.cmd`, pegar el token cuando lo pida y escribir el ID del activo (o dejarlo vacío para buscar por número de serie). La ventana muestra el resultado: activo actualizado, borrador nuevo creado (completar su número de inventario) o el motivo del rechazo.
- Si el equipo reporta un serial genérico o vacío, el script exige el ID del activo.
- Con ID del activo, el serial del equipo debe coincidir con el registrado; si no coincide, la captura se rechaza para no guardar los datos en el activo equivocado. Si el activo no tenía serial, se le registra el del equipo.
- Los datos que el equipo no reporta no borran lo que ya tenía la ficha.
- Borradores: un equipo que no estaba registrado se crea como borrador con la etiqueta **Pending review**. En `Capture devices` aparece el aviso "N drafts pending review", que abre el listado de activos filtrado (también disponible con el filtro **Review → Pending review**). Revisar los datos, asignar categoría y bodega correctas y registrar el número de inventario; al guardarlo desaparece la etiqueta. Un borrador no se puede asignar hasta tener número de inventario. Si el borrador era un error, retirarlo: deja de contar como pendiente.
- El payload puede crear/actualizar ficha técnica según serial/asset; no modifica inventario ni costos.
- Si el agente no está disponible, usar carga manual.

## Casos de UAT recomendados por rol

- Admin: crear activo completo, mover, asignar, devolver, descontinuar, exportar reportes.
- Manager: asignar dentro de su localización y confirmar bloqueo fuera de alcance.
- Supervisor: confirmar solo lectura.
- Usuario final: confirmar solo `My Assets`; escanear un computador nuevo y uno de otra persona, y disputar un traslado (UAT-69 a UAT-79).
- Super Admin: configurar el código de inventario; Admin y Manager: asignar códigos (UAT-80 a UAT-82).
- Admin sin costo: confirmar que no ve costos en pantalla ni exports.
- Admin con costo: confirmar costo visible solo en pantallas permitidas.
