# F0 · Permisos, reglas de negocio y flujos

**Relacionado:** `01-alcance-y-decisiones.md`, `02-modelo-datos.md`  
**Estado:** Actualizado con decisiones P-01, P-02, P-03, P-04, P-06, P-07, P-13, P-15, P-16, P-17 y P-18

## 1. Matriz de permisos

La fuente de roles es `Employee`: `is_superAdmin`, `is_admin`, `is_manager`, `is_supervisor`, `is_read_only`, `is_active` y `user`. El costo se controla con el flag explícito adicional `is_asset_cost_manager`, asignable solo por un superadmin o por un administrador que ya tiene ese permiso, nunca sobre sí mismo.

| Acción | Súper Admin / Admin | Manager | Supervisor | Usuario final | Solo lectura / RRHH |
|---|---|---|---|---|---|
| Ver catálogo de activos | Sí, todos | Sí, su localización exacta | Sí, su localización exacta | Solo sus activos asignados | Según permiso |
| Crear activo | Sí | No | No | No | No |
| Editar activo | Sí | No | No | No | No |
| Inactivar/descontinuar | Sí | No | No | No | No |
| Asignar activo | Sí | Sí, dentro de su localización exacta | Solicita / consulta | No | No |
| Desasignar / devolver | Sí | Sí, dentro de su localización exacta | Consulta | No | No |
| Reasignar | Sí | Sí, dentro de su localización exacta | No | No | No |
| Editar número de inventario | Sí | No; solo asigna el código pendiente en su localización exacta (P-17) | No, solo consulta | No | No |
| Ver costo | Solo con `is_asset_cost_manager` | No | No | No | No |
| Editar costo | Solo con `is_asset_cost_manager` | No | No | No | No |
| Asignar rol de costo | Solo superadmin o con `is_asset_cost_manager`; nunca a sí mismo | No | No | No | No |
| Ver uniformes | Sí | Sí, su localización exacta | Sí, su localización exacta | Solo los asignados | Según permiso |
| Crear/editar unidades de uniforme | Sí | No | No | No | No |
| Asignar uniforme | Sí | Sí, dentro de su localización exacta | Solicita / consulta | No | No |
| Ver vehículos | Sí | Sí, su localización exacta | Sí, su localización exacta | Solo los asignados | Según permiso |
| Crear/editar vehículos | Sí | No | No | No | No |
| Ver consumibles | Sí | Sí, su localización exacta | Sí, su localización exacta | No | Según permiso |
| Crear/editar proveedores | Sí | No | No | No | No |
| Registrar recepción/consumo/devolución | Sí | Sí, dentro de su localización exacta | No | No | No |
| Reportes | Todos | Su localización exacta, sin costo | Su localización exacta, sin costo | No | Según permiso, sin costo |
| Exportar PDF/Excel | Todos | Su localización exacta, sin costo | Su localización exacta, sin costo | No | Según permiso, sin costo |
| "Mis activos" | Sí | Sí | Sí | Sí, solo propios | Sí, solo propios |
| Ver software instalado de computadores/tablets (P-18) | Sí, todos | Solo los asignados a sí mismo | Solo los asignados a sí mismo | Solo los asignados a sí mismo | Solo los asignados a sí mismo; con flag de admin, todos |
| Escanear su equipo asignado (ficha técnica, P-15) | Sí, solo los asignados a sí mismo | Sí, solo los asignados a sí mismo | Sí, solo los asignados a sí mismo | Sí, solo los asignados a sí mismo | Sí, solo los asignados a sí mismo |
| Dar de alta o trasladarse un computador por escaneo (P-17) | Sí, a sí mismo | Sí, a sí mismo | Sí, a sí mismo | Sí, a sí mismo | Sí, a sí mismo |
| Disputar un traslado (P-17) | Sí, si le quitaron el equipo | Sí, si le quitaron el equipo | Sí, si le quitaron el equipo | Sí, si le quitaron el equipo | Sí, si le quitaron el equipo |
| Asignar código a equipos pendientes (P-17) | Sí, todos | Sí, su localización exacta | No | No | No |
| Resolver disputas y "pendiente de ubicación" (P-17) | Sí | No | No | No | No |
| Configurar el código de inventario (P-17) | Solo superadmin | No | No | No | No |

### Reglas de implementación

- Toda vista requiere `login_required`.
- Los permisos se validan en servidor con decoradores/helpers, no solo en el template.
- El manager solo opera sobre su localización exacta; no hay localizaciones hijas ni herencia.
- El supervisor solo consulta/solicita, salvo que otra decisión posterior amplíe su alcance.
- El usuario final solo ve asignaciones activas o históricas de su propio `Employee`.
- El costo se excluye del queryset para perfiles sin `is_asset_cost_manager`; no se oculta solo con CSS.
- Las exportaciones usan el mismo selector seguro de costo.
- El flag de costo no se concede automáticamente a administradores; se asigna explícitamente desde la administración de roles, solo por un superadmin o un administrador con `is_asset_cost_manager`. Nadie puede cambiar su propio flag; el intento se audita como `denied`.
- Todo intento denegado de modificar costo o inventario se registra en `AssetAuditLog` con acción `denied`.
- Las mutaciones usan POST y CSRF; no se aceptan cambios por GET.
- El endpoint del agente exige token de dispositivo activo y revocable.
- El autoescaneo (P-15) no da permisos sobre activos ajenos: el ticket se emite y se valida contra una asignación activa del propio empleado. Ni siquiera un admin puede emitir tickets para equipos que no tiene asignados; para eso usa el agente de P-06.
- Las denegaciones del autoescaneo se auditan fuera de la transacción de captura, para que el rollback no las borre.
- El escaneo de P-17 es el único camino por el que un usuario se lleva un equipo asignado a otro: exige su confirmación, deja auditoría y envía correo al responsable anterior. No da ningún otro permiso sobre activos ajenos.
- El software instalado (P-18) se filtra en servidor: el selector devuelve una lista vacía sin permiso, la pestaña no se dibuja y los nombres de programas se quitan del historial y del PDF técnico. Ver la ficha de un equipo no basta para ver su software.

## 2. Reglas de negocio por requerimiento

### RF-01 · Registro y catálogo

- Categorías configurables con `kind` y flags de ficha.
- Activo con marca, modelo, serial, categoría, estado, bodega y foto opcional.
- Serial único cuando se informa.
- Todo activo nuevo nace `available` en una bodega.
- No se asigna si no está `available`.
- Se guarda usuario y fecha de creación/modificación.
- Inactivar categoría no elimina activos.

### RF-02 · Alta manual

- Formulario manual sin captura automática.
- Campos técnicos opcionales para periféricos y mobiliario.
- Permite categoría, bodega, estado inicial y número de inventario.
- El activo queda disponible en bodega central.
- Mensajes claros para faltantes y duplicados.

### RF-03 · Número de inventario físico

- Digitado por usuario autorizado o generado por el sistema, según la configuración (P-17).
- Obligatorio para activos serializados cuando la categoría lo exige, salvo los equipos dados de alta por escaneo (P-17), que quedan pendientes de código hasta que un admin o un manager de su localización se lo asigna.
- Único global y no reutilizable.
- Visible en ficha, listados, búsquedas, etiquetas y reportes.
- Uniformes: cada prenda es una unidad serializada con `uniform_code` propio; no exige `inventory_number` por defecto.
- Consumibles: se controlan por lote y proveedor, no por inventario individual.

### RF-04 · Ficha técnica

- Campos técnicos definidos y origen (`manual`/`agent`).
- La ficha se crea aunque falten datos.
- El inventario lo registra el usuario autorizado.
- Se adapta a computador/tablet; uniformes y vehículos usan su ficha.
- Muestra última actualización y usuario.
- Exportable a PDF.
- No expone costo a perfiles no autorizados.

#### RF-04 · Software instalado (P-18)

- Los dos scripts de Windows, la captura de TI (P-06) y el autoescaneo (P-15), leen el software instalado del registro (claves `Uninstall` de HKLM 64 y 32 bits y de HKCU). Descartan componentes del sistema, parches y duplicados. No se usa `Win32_Product`.
- Cada captura reemplaza la lista del equipo. Si la captura no trae software o la lectura falla en el equipo, se conserva la lista anterior; una lista vacía la borra.
- Los textos largos se recortan en vez de rechazar la captura; más de 1500 programas sí la rechaza.
- **Quién lo ve:** superadmin, admin (también con solo lectura) y `is_staff` ven el software de todos los computadores y tablets. Cualquier otro usuario lo ve solo en el equipo que tiene asignado hoy (asignación sin `returned_at`). Managers y supervisores no ven el software de los equipos de su localización. Al registrar la devolución, el empleado deja de verlo.
- **Pestaña "Software":** en el detalle de computadores y tablets, entre Technical y History. Muestra el total de programas, la fecha y el origen de la última captura, un buscador por nombre, versión o fabricante y una tabla Name, Version, Publisher e Installed de 10 filas por página.
- **Historial:** `AssetVersion` y la auditoría guardan solo un resumen (total, agregados y quitados, hasta 50 nombres; `02-modelo-datos.md` §4.7). History y el PDF técnico ocultan ese resumen a quien no puede ver el software; lo guardado no cambia.

### RF-05 · Captura automática

- La interfaz "Get System Data" muestra el estado del agente o las instrucciones de captura; no ejecuta hardware desde el navegador.
- El navegador no lee hardware; el agente local Windows/WMI-CIM es externo.
- El agente envía `POST /assets/api/capture/` con `Authorization: Bearer <token>`.
- El token es por usuario/dispositivo, se guarda hasheado y es revocable.
- Al emitirlo se elige el vencimiento: 7, 30 (por defecto) o 90 días, o `Never`. Un token vencido responde 401 y aparece como `Expired` en Capture devices; para seguir capturando se usa **Renew token** en ese dispositivo (también para uno revocado): genera un token nuevo con el vencimiento elegido, conserva el identificador del equipo e invalida el anterior.
- Solo un administrador de activos (`can_manage_assets`) puede emitir, renovar o revocar tokens; el servicio lo verifica y audita el intento denegado, aunque se llame fuera de la vista.
- Payload permitido: `asset_id` opcional, `hostname`, `os_name`, `os_version`, `architecture`, `processor`, `cores`, `threads`, `ram_total_mb`, `disks[]`, `gpu`, `mac_addresses[]`, `serial_number`, `captured_at`, `agent_version` y `software[]` (P-18, ver RF-04).
- El endpoint no acepta `inventory_number` ni campos de costo.
- Si `asset_id` existe, actualiza ese activo.
- Si no hay `asset_id` pero el serial coincide, actualiza el activo existente.
- Sin `asset_id`, un serial vacío o genérico (`To be filled by O.E.M.`, `Default string`, etc.) no identifica al equipo: la captura se rechaza con `This computer reports no usable serial number (<serial>). Send the asset_id of the asset to update.`, no busca ni crea activos y queda auditada como `denied`. La búsqueda por serial no distingue mayúsculas ni espacios al inicio o al final.
- Con `asset_id`, si el activo ya tiene un serial real (no vacío ni genérico), el serial detectado debe coincidir (sin distinguir mayúsculas ni espacios). Si no coincide, la captura se rechaza con el código `serial_mismatch` y el mensaje `This computer's serial number (<detectado>) does not match asset #<id> (<registrado>). Check the asset ID.`; nada se modifica y queda auditada como `denied`. Si el activo no tiene serial real y el equipo reporta uno real, ese serial se registra en el activo, salvo que ya pertenezca a otro activo: en ese caso se rechaza con `serial_in_use` (`The serial number <serial> is already registered for asset #<id>. Check the asset ID.`).
- Los campos técnicos que llegan vacíos no borran el valor que ya tenía la ficha, igual que en el autoescaneo.
- Si no hay coincidencia, crea un activo borrador en la categoría/bodega por defecto, sin número de inventario.
- El borrador queda en "Pending review" (`needs_review`). El administrador lo revisa desde el filtro Review del listado o el aviso de Capture devices, corrige los datos y registra el número de inventario; eso quita la marca. Mientras tenga la marca no se puede asignar (`Complete the inventory number before assigning this asset.`). Editarlo sin número de inventario no quita la marca. Los borradores inactivos, retirados o descontinuados no cuentan como pendientes. La única excepción es el escaneo de P-17, que crea el equipo y lo asigna en la misma operación con la misma marca.
- Si el agente no está, se informa y se habilita entrada manual.
- La captura se audita con fecha, usuario, dispositivo, IP y `agent_version`.

#### RF-05 · Autoescaneo del equipo asignado (P-15)

- Disponible en My Assets (escritorio) para cada asignación activa del usuario cuyo activo sea `computer` o `tablet` y esté `assigned`.
- "Scan this computer" es un POST con CSRF: crea un ticket y descarga `scan-<asset_id>.cmd`. El navegador sigue sin leer hardware.
- Ticket: de un solo uso, vence a los 30 minutos, ligado a usuario + activo + asignación; se guarda hasheado. Solo puede haber un ticket pendiente por usuario y activo: mientras exista uno vigente, el servidor rechaza otro con `scan_in_progress` (409) y My Assets muestra "Waiting for scan…" con el botón deshabilitado y la opción "Cancel scan". Cancelar marca el ticket como `cancelled` (auditoría `cancel_scan_ticket`); si después se ejecuta ese archivo, la consola indica que el escaneo fue cancelado (`ticket_cancelled`). Un ticket pendiente vencido se marca `expired` al pedir otro. Máximo 10 tickets por usuario por hora.
- El script ejecuta PowerShell, captura los mismos campos del contrato de P-06 y envía `POST /assets/api/self-scan/` con `Authorization: Bearer <ticket>`. Requiere Windows 10/11.
- Al recibir la captura, el servidor revalida: ticket vigente y sin usar, usuario y empleado activos, asignación todavía activa para ese empleado y activo `computer`/`tablet`.
- Serial: si el activo tiene `serial_number`, el serial detectado debe coincidir (sin distinguir mayúsculas ni espacios). Un serial genérico (`To be filled by O.E.M.`, `Default string`, `System Serial Number`, `0`, vacío, etc.) nunca cuenta como coincidencia. Si el activo no tiene serial registrado, el autoescaneo se rechaza: sin serial no se puede verificar que se ejecutó en el equipo correcto.
- **Mensaje de serial no coincidente (P-16):** si el serial detectado no coincide con el registrado, se rechaza con el código `serial_mismatch` y este texto (interfaz en inglés): `The serial number of this computer (<detectado>) does not match the serial number registered for this asset (<registrado>). Run the scan on your assigned computer or ask an administrator to check the registered serial number.` Si el serial es genérico, código `serial_generic`: `This computer reports a generic serial number (<detectado>) that cannot be verified. Ask an administrator to check this computer.` Si el activo no tiene serial registrado, código `serial_missing`: `This asset has no registered serial number, so the scan cannot be verified. Ask an administrator to register the serial number of this computer.` El mensaje se muestra en la consola del script, en la espera de My Assets y queda en la auditoría `denied`.
- El activo lo define el ticket: si el payload trae `asset_id` y no coincide, se rechaza.
- El autoescaneo de P-15 nunca crea activos ni modifica `inventory_number`, costo, `serial_number`, estado, bodega ni asignación. El alta y el traslado van por P-17, con su propio botón y ticket.
- Los campos vacíos o ausentes del payload no borran los valores existentes de la ficha.
- También reemplaza la lista de software con las reglas de RF-04 (P-18), con origen `self_scan`. Un escaneo rechazado no la toca.
- Todo intento consume el ticket, sea exitoso o rechazado. Tras un rechazo el usuario genera otro.
- Origen de la ficha y de la versión: `self_scan`. Auditoría de emisión, captura y denegación con usuario, activo, IP, fecha y `agent_version`.
- Los usuarios solo móviles no tienen enlace a My Assets en la app móvil; queda fuera de alcance por ahora.
- **Espera automática:** al presionar "Scan this computer", My Assets descarga el script y muestra "Waiting for the scan…" con la cuenta regresiva del ticket. Cada 3 segundos consulta `GET /assets/my-assets/scan-status/<ticket_id>/` (requiere sesión; solo tickets propios) hasta que el resultado sea capturado, rechazado o vencido, y muestra el resultado sin recargar la página. Si el usuario cierra la página, el ticket sigue siendo válido y al volver a My Assets la espera se reanuda o se ve el último resultado. Al capturar, un modal "Scan completed" resume el resultado y redirige a los 10 segundos al detalle del activo en la pestaña Technical ("Stay here" o la X cancelan la redirección). Si se rechaza o vence, un modal de error muestra el motivo, sin redirección; en `serial_mismatch` compara el serial del equipo con el registrado.
- Se habilita con el ajuste `ASSETS_SELF_SCAN_ENABLED`, **encendido por defecto**; se apaga con `0`. Funciona sobre HTTP; HTTPS es recomendado porque el ticket viaja en el archivo descargado y en la captura, pero no es obligatorio: el ticket es de un solo uso, vence en 30 minutos y solo puede escribir la ficha técnica de ese equipo con serial coincidente.

#### RF-05 · Alta y traslado de equipos por escaneo (P-17)

- **Entrada:** botón "Scan a computer" en My Assets (escritorio), para todo usuario con `Employee` activo. Antes de descargar, el usuario acepta la advertencia `By scanning, you confirm that this computer is company property.`; la consola la repite. El POST con CSRF crea un ticket de un solo uso, ligado al usuario y no a un activo, con el mismo vencimiento, límite por hora y regla de un ticket pendiente que P-15, y descarga el script.
- Solo Windows 10/11. Las tablets Android van en una fase siguiente. Se apaga con `ASSETS_SELF_SCAN_ENABLED`; no hay modo campaña.
- El script captura los mismos campos de P-06, el software de P-18, el tipo de equipo (chasis que reporta Windows: laptop, escritorio, etc.) y los monitores y periféricos conectados, que se guardan como información del equipo sin crearlos como activos.
- **Rechazos**, con auditoría `denied`: máquina virtual detectada por el script; serial genérico o vacío, porque no identifica el equipo; la persona ya tiene 3 computadores o tablets asignados.
- **El servidor decide según el serial**, sin distinguir mayúsculas ni espacios:
  - **No registrado:** crea el activo en la categoría `COMPUTER`, en la bodega central, con la ficha técnica y sin número de inventario, marcado "Pending review" (pendiente de código). Lo asigna a quien escanea en la misma transacción; es la única excepción a la regla de no asignar sin número de inventario.
  - **Registrado y sin asignar:** lo asigna directo.
  - **Asignado al mismo usuario:** actualiza la ficha con las reglas de P-15.
  - **Asignado a otro usuario (A):** la espera de My Assets muestra el nombre de A y pide confirmar el traslado. Al confirmar, cierra la asignación de A y crea la nueva en la misma transacción, también entre localizaciones distintas. A recibe un correo. Sin confirmación no cambia nada.
  - **Retirado, descontinuado o en mantenimiento:** lo asigna igual y avisa a los admins (excepción a RF-08 solo para el escaneo). Un activo inactivo (`is_active=False`) se trata igual: se reactiva, se asigna y se avisa.
  - **Serial de un activo que no es computador ni tablet:** se rechaza (`not_a_computer`).
- **Localización:** `Employee.Location` del que escanea. Si no tiene, la asignación queda sin localización y "pendiente de ubicación" (ver RF-09).
- **Disputa:** durante 7 días desde el traslado, A puede disputarlo desde My Assets con un motivo, siempre que el equipo siga con quien lo escaneó. Si cambió de manos después (p. ej. A lo recuperó con otro escaneo), ya no se puede disputar (`transfer_changed`) y deja de aparecer en "Transferred from you"; los traslados ya disputados o resueltos se siguen mostrando con su resultado (Paulo, 2026-12-23). Un admin la resuelve: confirma el traslado o lo revierte, devolviendo el equipo a A.
- **Avisos:** los equipos retirados, descontinuados o en mantenimiento asignados por escaneo y las disputas abiertas aparecen en un filtro del listado y se envían por correo a los usuarios que administran activos (`can_manage_assets`).
  - El filtro es "Scan alerts", dentro de "Review" del listado, y solo lo ven los admins; el dashboard muestra el conteo. El aviso de un equipo queda en `Asset.scan_alert` hasta que un admin pulsa "Mark reviewed" en la ficha. La disputa sale del filtro al resolverse.
  - Correos (Brevo): a A al confirmarse el traslado; a los admins por cada aviso de escaneo y por cada disputa abierta; a A y a quien escaneó cuando un admin resuelve la disputa, con el resultado y la nota. Destinatarios admin: `Employee` activos con `is_superAdmin` o `is_admin`, sin `is_read_only`, y usuarios `is_staff`. Se envían al confirmar la transacción; si Brevo falla o no hay `BREVO_API_KEY`, la operación sigue y solo queda en el log.
- **Resolución de la disputa:** pantalla `/assets/transfers/<id>/resolve/`, solo admin, con nota opcional de hasta 500 caracteres. "Confirm" deja el equipo con quien escaneó; "Revert" lo devuelve a A en su localización anterior, sin el tope de 3. Se rechaza si el equipo cambió de manos o A ya no está activo.
- **Disputa abierta:** mientras un equipo tenga una disputa abierta, nadie se lo puede trasladar ni asignar por escaneo (`transfer_disputed`, 409, auditado como `denied`); quien lo tiene sí puede escanearlo para actualizar la ficha. Se revisa al recibir el escaneo y otra vez al confirmar el traslado. Si el equipo cambió de manos por otra vía (p. ej. una reasignación manual), "Confirm" y "Revert" se rechazan y la pantalla de resolución solo ofrece "Close dispute", que deja el traslado en `closed` sin tocar la asignación y avisa a A y a quien escaneó (Paulo, 2026-12-23).
- **Código de inventario:** un superadmin define en una pantalla de configuración si se genera solo y su formato (prefijo y largo del consecutivo, p. ej. `WC-00001`). Habilitado, el sistema genera el siguiente código al asignarlo; apagado, se digita a mano. Lo asignan los admins sobre cualquier equipo y los managers solo sobre equipos asignados en su localización exacta. Asignarlo quita la marca "Pending review".
  - Implementado en P17-6: la configuración es `/assets/inventory-code/settings/`, solo para `is_superAdmin` (no basta `is_staff`). En la ficha, el equipo sin número muestra "Generate inventory number" o un campo para digitarlo. Si el código generado ya existe en otro activo, se salta al siguiente. Un equipo que ya tiene número no se cambia desde ahí; se edita con "Edit Asset". El manager no puede asignarlo a un equipo con ubicación pendiente, porque queda fuera de su alcance.
  - Ubicación pendiente: un admin la completa desde "Active assignment" en la ficha, con cualquier localización activa. El listado tiene el filtro "Pending location" dentro de "Review" y el dashboard muestra el conteo, solo para admins.
- **Auditoría:** emisión del ticket, alta, asignación, traslado, disputa, resolución, aviso y asignación de código, con usuario, activo, IP y fecha.
- **Sin HTTPS:** el cliente confirmó que no habrá. Un ticket interceptado permitiría dar de alta un equipo o pedir un traslado; se acepta porque el ticket es de un solo uso, vence en 30 minutos y todo queda auditado.

### RF-06 · Upgrades e historial

- "Update Data" crea una nueva versión, no sobrescribe.
- Cada versión guarda fecha, usuario, origen y campos modificados.
- La ficha muestra versión vigente y anteriores.
- El historial sobrevive a cambios de empleado o bodega.
- Un upgrade no altera inventario ni historial de asignaciones.

### RF-07 · Bodega central

- Bodega central con activos disponibles.
- Las bodegas son independientes de `Locations`; pueden tener subbodegas mediante `Warehouse.parent`.
- Toda entrada, salida o transferencia se registra.
- Se refleja saldo y ubicación actual.
- No se asigna activo no disponible.
- Movimiento guarda fecha, usuario y motivo.
- Filtros por categoría, marca, modelo e inventario.

### RF-08 · Descontinuados

- Subbodega dependiente de la central mediante `Warehouse.parent`.
- Activo descontinuado no asignable. Excepción P-17: el escaneo asigna un equipo descontinuado o retirado y avisa a los admins.
- Se registra motivo, fecha, usuario y observaciones.
- Se distingue descontinuado de baja definitiva.
- Listado exportable.
- No se agrega jerarquía a `Locations`.

### RF-09 · Asignación

- Uno o varios activos por empleado.
- Localización por defecto: `Employee.Location`.
- Por escaneo (P-17), si el empleado no tiene `Employee.Location`, la asignación queda sin localización y "pendiente de ubicación". Hasta que un admin la complete, solo la ven los admins, porque no entra en el alcance de ningún manager.
- El tope de 3 computadores o tablets por persona aplica solo al escaneo (P-17), no a la asignación de un admin o manager.
- Permite localización adicional de `employeeLocation`.
- La localización de la asignación es exacta y se usa para reportes y alcance del manager.
- No hay localizaciones hijas.
- Solo activos disponibles y empleados activos.
- Una sola asignación activa por activo.
- Guarda fecha, responsable y observaciones.
- Actualiza estado del activo.

### RF-10 · Desasignación y reasignación

- Cierra asignación desde empleado o activo.
- Registra fecha, motivo, usuario y estado final.
- Permite devolver a bodega central o reasignar en una operación.
- Muestra pendientes de devolución de empleados inactivos o con baja.
- Usa `is_active=False` y castea `termination_date` a fecha en el reporte; si es inválida, la muestra como "sin fecha válida".
- Conserva historial completo.
- No se ejecuta data migration para `termination_date`.

### RF-11 · Mis activos

- Solo activos asignados al empleado autenticado.
- Muestra ficha, fecha de entrega, localización y estado.
- No muestra costo, proveedor ni datos administrativos.
- No permite editar inventario ni reasignar.
- Única acción de escritura permitida: el autoescaneo de la ficha técnica de sus propios computadores/tablets asignados (P-15). No modifica inventario, costo, estado ni asignación.
- En el detalle de sus computadores/tablets asignados ve la pestaña "Software" con el software instalado (P-18). Deja de verla al devolver el equipo.
- Botón "Scan a computer" con la advertencia de propiedad, para dar de alta o trasladarse un computador (P-17). Si le trasladaron un equipo a otra persona, ve la acción "Dispute transfer" durante 7 días.
- Legible en escritorio y móvil.

### RF-12 · Roles y costo

- Reutiliza roles de `Employee`.
- Agrega `is_asset_cost_manager` para ver/editar costo.
- El flag lo asigna quien ya administra roles; no se concede automáticamente.
- Ficha con costo de adquisición, fecha de compra, proveedor y reposición.
- Costo visible/editable solo con el flag.
- Vistas, templates, reportes y exportaciones ocultan costo.
- Servidor rechaza modificaciones no autorizadas.
- Denegación se registra y muestra mensaje.

### RF-13 · Auditoría y reportes

- Audita altas, ediciones, movimientos, asignaciones, devoluciones, descontinuaciones, reemplazos, capturas y cambios de costo.
- Cada registro incluye usuario, fecha, acción y valores anteriores/nuevos.
- Filtros por localización, estado, categoría y empleado.
- Exportación PDF y hoja de cálculo.
- Reportes no administradores sin costo.
- Reporte de pendientes usa `is_active` y parseo seguro de `termination_date`.

### RF-14 · Uniformes

- Ficha manual por usuario con permiso.
- Cada prenda es un `Asset` serializado con `UniformDetail` y `uniform_code` único.
- Campos: tipo de prenda, talla, color, lote, código individual, fecha de entrega, reposición, estado, empleado y costo restringido.
- Asignación a empleado activo con responsable y localización exacta.
- Reposición: cierra la asignación anterior y asigna una nueva prenda; se audita como `replacement`.
- Devolución: cierra asignación y deja la prenda disponible.
- Pendientes al dar de baja al empleado.
- Historial por empleado y por prenda.
- No se controla stock por cantidad.

### RF-15 · Vehículos

- Ficha manual por usuario con permiso.
- Placa y VIN únicos; marca, modelo, año, color, tipo, kilometraje y costo restringido.
- Asignación a empleado y localización con fecha y kilometraje inicial/final.
- Documentos SOAT, tecnomecánica y seguro con vencimientos y alertas.
- Estados: disponible, asignado, mantenimiento, descontinuado, baja.
- Historial de asignaciones, kilometraje y devoluciones.
- Reportes por localización, estado y documentos próximos a vencer.
- P-05 pendiente: archivos adjuntos de documentos.

### RF-16 · Consumibles

- Distingue propiedad de empresa o tercero.
- Usa `Provider` con asociación opcional a `vendor`/`subcontractor`.
- Un mismo material puede recibirse de distintos proveedores.
- Recepción por material, lote, cantidad, unidad, fecha, proveedor y proyecto/orden.
- Consumo por instalación, responsable y fecha; descuenta saldo.
- Devolución o sobrante al proveedor; saldo pendiente de conciliación.
- Existencias por bodega, proyecto, proveedor y lote; alerta de stock mínimo.
- Reportes de consumo y saldo; no se deprecia ni se trata como activo serializado.
- Solo se controla stock de materiales de instalación.

## 3. Flujos principales

### 3.1 Alta manual de activo

```text
Menú Asset Inventory > Assets > New Asset
  -> Seleccionar categoría (define ficha)
  -> Completar datos generales
  -> Bodega inicial (default: central)
  -> Estado inicial = available
  -> Número de inventario (si aplica; manual)
  -> Foto opcional
  -> Guardar
  -> Movimiento de entrada + auditoría + versión inicial
```

### 3.2 Alta asistida por agente

```text
Ficha de activo > "Get System Data"
  -> La interfaz muestra estado del agente o instrucciones; no ejecuta comandos remotos
  -> Agente externo captura WMI/CIM
  -> POST /assets/api/capture/ con Bearer token de usuario/dispositivo
  -> Servidor valida token activo/revocable y payload permitido
  -> Si asset_id: actualiza ese activo
  -> Si no hay asset_id y el serial coincide: actualiza el activo existente
  -> Si no coincide: crea activo borrador en categoría/bodega por defecto
  -> No acepta inventory_number ni costo
  -> Devuelve asset_id, created, updated_fields, missing_fields, errors
  -> Usuario revisa, corrige y registra número de inventario
  -> Guarda
  -> Si trae software: reemplaza la lista del equipo y guarda solo un resumen en la versión (P-18)
  -> Auditoría agent_capture + versión
  -> Si agente no disponible: mensaje y entrada manual
```

### 3.3 Upgrade

```text
Ficha de activo > "Update Data"
  -> Captura nuevos datos
  -> Diff contra versión vigente
  -> Crear AssetVersion con snapshot y changed_fields
  -> Actualizar ficha técnica
  -> Auditoría de upgrade
  -> No tocar inventario ni historial de asignaciones
```

### 3.4 Asignación

```text
Activo disponible > Assign
  -> Seleccionar empleado activo
  -> Localización default = Employee.Location
  -> Localización adicional opcional de employeeLocation
  -> La localización guardada es exacta; no hay hijos
  -> Fecha, responsable, observaciones
  -> Validar activo available y sin asignación activa
  -> Crear AssetAssignment
  -> Activo pasa a assigned
  -> Movimiento de salida + auditoría
```

### 3.5 Desasignación / devolución / reasignación

```text
Activo asignado o ficha de empleado > Unassign
  -> Motivo
  -> Decidir: Return to central warehouse | Reassign
  -> Si return: cerrar asignación, activo available, movimiento de entrada
  -> Si reassign: cerrar asignación y crear nueva en la misma transacción
  -> Auditoría con valores anteriores/nuevos
  -> Si empleado inactivo: reporte de pendientes con is_active=False
  -> termination_date se castea de forma segura; inválido = "sin fecha válida"
```

### 3.6 Descontinuación y baja

```text
Activo disponible/asignado > Discontinue
  -> Motivo, fecha, observaciones, destino
  -> Mover a bodega de descontinuados
  -> Estado discontinued; no asignable
  -> Si baja definitiva: estado retired; conservar historial
```

### 3.7 Uniforme serializado

```text
Uniformes > Nueva unidad
  -> Crear Asset (categoría uniform) + UniformDetail
  -> Código individual único (uniform_code), talla, lote, color
  -> Prenda disponible en bodega
Uniformes > Asignar
  -> Seleccionar empleado activo y localización exacta
  -> Crear AssetAssignment
  -> Prenda pasa a assigned
Uniformes > Devolver
  -> Cerrar asignación
  -> Prenda vuelve a available
Uniformes > Reponer
  -> Cerrar asignación anterior
  -> Asignar nueva prenda (replaces_uniform)
  -> Auditoría replacement
Baja de empleado
  -> Reporte de prendas pendientes de devolución
```

### 3.8 Vehículo

```text
Vehículos > Nueva ficha
  -> Placa/VIN únicos, marca, modelo, año, color, tipo, kilometraje
  -> Documentos y vencimientos
  -> Asignación a empleado/localización con kilometraje inicial
  -> Devolución con kilometraje final
  -> Alertas de documentos próximos a vencer
```

### 3.9 Consumibles

```text
Consumibles > Proveedores
  -> Crear Provider (vendor/subcontractor opcionales)
Consumibles > Recepción
  -> Material, lote, cantidad, unidad, proveedor, proyecto/orden
  -> Aumenta stock del lote
Consumibles > Consumo
  -> Instalación/proyecto, responsable, cantidad
  -> Disminuye stock, valida saldo
Consumibles > Devolución
  -> Sobrante al proveedor; saldo pendiente de conciliación
  -> No supera lo consumido del lote en ese proyecto menos lo ya devuelto
Consumibles > Reportes
  -> Existencias por bodega/proyecto/proveedor/lote
  -> Alertas de stock mínimo
```

### 3.10 Mis activos

```text
Login usuario final > My Assets
  -> Consultar asignaciones activas e históricas propias
  -> Ver ficha permitida, fecha, localización y estado
  -> Sin costo, proveedor ni datos administrativos
  -> Sin acciones de edición, salvo "Scan this computer" en sus computadores/tablets (flujo 3.11)
```

### 3.11 Autoescaneo del equipo asignado (P-15)

```text
My Assets (escritorio) > fila de computador/tablet asignado > "Scan this computer"
  -> POST con CSRF: el servidor valida asignación activa propia y límite de tickets
  -> Crea ticket de un solo uso (30 min) y descarga scan-<asset_id>.cmd
  -> El usuario ejecuta el archivo en ESE equipo (Windows puede pedir "Ejecutar de todas formas")
  -> PowerShell captura WMI/CIM
  -> POST /assets/api/self-scan/ con Bearer <ticket>
  -> Servidor revalida ticket, usuario, asignación y serial; marca el ticket como usado
  -> Si es válido: actualiza ComputerAssetDetail sin borrar campos con valor
     + reemplaza el software si llegó (P-18)
     + AssetVersion (self_scan) + auditoría self_capture
  -> Si no: rechazo con motivo y código (p. ej. serial_mismatch, P-16) + auditoría denied persistida
  -> La consola muestra el resultado
  -> My Assets, que consulta el estado cada 3 s, muestra el resultado sin recargar:
     capturado (campos actualizados), rechazado (mensaje) o vencido
```

### 3.12 Alta y traslado de equipos por escaneo (P-17)

```text
My Assets (escritorio) > "Scan a computer"
  -> Acepta la advertencia de propiedad
  -> POST con CSRF: ticket de un solo uso ligado al usuario y descarga del script
  -> El script rechaza máquinas virtuales; captura ficha, software, tipo de equipo y periféricos
  -> El servidor valida ticket, serial real y tope de 3 equipos
  -> Según el serial:
     no registrado      -> crea en COMPUTER, bodega central, Pending review, y asigna
     sin asignar        -> asigna
     del mismo usuario  -> actualiza la ficha (P-15)
     de otro usuario A  -> My Assets muestra a A y pide confirmar
                           -> confirma: traslado inmediato + correo a A
                           -> A puede disputar 7 días; un admin confirma o revierte
     retirado, descontinuado o en mantenimiento -> asigna y avisa a los admins
  -> Sin Employee.Location: asignación "pendiente de ubicación"
  -> Admin, o manager de la localización, asigna el código (generado o digitado)
```

## 4. Navegación propuesta

```text
Sidebar > Asset Inventory
  ├── Dashboard
  ├── Assets
  │   ├── List
  │   ├── New Asset
  │   ├── Available
  │   └── Discontinued
  ├── Assignments
  │   ├── Active
  │   ├── Pending Returns
  │   └── History
  ├── Uniforms
  │   ├── Units
  │   ├── Assignments
  │   └── Pending Returns
  ├── Vehicles
  │   ├── List
  │   ├── Documents
  │   └── Expiring Documents
  ├── Consumables
  │   ├── Providers
  │   ├── Materials
  │   ├── Lots / Stock
  │   ├── Movements
  │   └── Reconciliation
  ├── My Assets
  └── Reports
      ├── Inventory by Location
      ├── Inventory by Status
      ├── Inventory by Category
      ├── Inventory by Employee
      ├── Available Assets
      ├── Discontinued Assets
      ├── Uniforms
      ├── Vehicles
      └── Consumables
```

## 5. Wireframes funcionales

### 5.1 Listado de activos

```text
+----------------------------------------------------------------------------------+
| Asset Inventory > Assets                                      [New Asset]        |
+----------------------------------------------------------------------------------+
| Filters: [Category v] [Status v] [Warehouse v] [Location v] [Search........]     |
+----------------------------------------------------------------------------------+
| Inventory | Name        | Category | Brand | Model | Serial | Status | Warehouse |
|-----------|-------------|----------|-------|-------|--------|--------|-----------|
| INV-001   | Laptop      | Computer | Dell  | 5420  | SN123  | Avail. | Central   |
| INV-002   | Monitor     | Periph.  | LG    | 24"   | SN456  | Assign.| Central   |
+----------------------------------------------------------------------------------+
| [Export PDF] [Export Excel]                                      Page 1 of N     |
+----------------------------------------------------------------------------------+
```

### 5.2 Ficha de activo

```text
+----------------------------------------------------------------------------------+
| Asset INV-001 · Laptop Dell 5420                         [Edit] [Assign] [More] |
+----------------------------------------------------------------------------------+
| General | Technical | Software** | Assignment | History | Cost* | Photos         |
+----------------------------------------------------------------------------------+
| Status: Available      Warehouse: Central        Location: Main Office           |
| Serial: SN123          Inventory: INV-001        Category: Computer              |
| Brand: Dell            Model: 5420               Created: 2026-12-07 by admin    |
+----------------------------------------------------------------------------------+
| Technical: OS, CPU, RAM, Disk, GPU, MAC, Capture source/date                     |
| * Cost tab visible only with is_asset_cost_manager                               |
| ** Software tab only for admins and the current assignee (P-18)                  |
+----------------------------------------------------------------------------------+
```

### 5.3 Formulario de alta

```text
+----------------------------------------------------------------------------------+
| New Asset                                                                        |
+----------------------------------------------------------------------------------+
| Category* [Computer v]   Warehouse* [Central v]   Status* [Available v]          |
| Name* [________________] Brand [________] Model [________]                       |
| Serial [______________] Inventory [__________] (manual, unique if required)      |
| Description [____________________________________________________________]        |
| [Photo optional]                                                                 |
| [Save] [Cancel]                                                                  |
+----------------------------------------------------------------------------------+
```

### 5.4 Ficha técnica

```text
+----------------------------------------------------------------------------------+
| Technical Sheet                                          [Get System Data]       |
+----------------------------------------------------------------------------------+
| Source: Agent / Manual        Last update: 2026-12-07 10:15 by jdoe              |
| OS [Windows 11] Version [23H2] Architecture [x64] Hostname [PC-001]              |
| CPU [Intel i7] Cores [8] Threads [16] RAM [16384 MB]                             |
| Disks [SSD 512 GB] GPU [Intel Iris] MAC [AA:BB:CC:DD:EE:FF]                      |
| Capture date [2026-12-07 10:15] Agent version [1.0.0]                            |
| [Update Data] [Save]                                                             |
+----------------------------------------------------------------------------------+
```

### 5.5 Asignación

```text
+----------------------------------------------------------------------------------+
| Assign Asset INV-001                                                             |
+----------------------------------------------------------------------------------+
| Employee* [John Doe v]          Employee location: Main Office                   |
| Delivery location* [Main Office v]  Additional employee location [optional v]    |
| Date* [2026-12-07]  Responsible* [admin]                                         |
| Observations [__________________________________________________________]        |
| [Assign] [Cancel]                                                                |
+----------------------------------------------------------------------------------+
```

### 5.6 Mis activos

```text
+----------------------------------------------------------------------------------+
| My Assets                                                                        |
+----------------------------------------------------------------------------------+
| Item       | Type     | Delivered  | Location    | Status   | Detail             |
|------------|----------|------------|-------------|----------|--------------------|
| Laptop     | Computer | 2026-12-01 | Main Office | Assigned | [View] [Scan]      |
| Uniform    | Uniform  | 2026-11-15 | Main Office | Assigned | [View]             |
+----------------------------------------------------------------------------------+
| No cost, supplier, inventory edit or reassignment actions.                       |
| [Scan] = "Scan this computer" (P-15), only for assigned computers/tablets.       |
| [Scan a computer] registers or transfers a computer to you (P-17).               |
| Transferred to J. Perez on 2026-12-20  [Dispute transfer] (7 days, P-17)         |
| Last scan: 2026-12-16 10:15 (self scan)                                          |
+----------------------------------------------------------------------------------+
```

### 5.7 Consumibles

```text
+----------------------------------------------------------------------------------+
| Consumables > Lots                                                               |
+----------------------------------------------------------------------------------+
| Material | Lot    | Warehouse | Provider | Project | On Hand | Min | Status      |
|----------|--------|-----------|----------|---------|---------|-----|-------------|
| Cable    | L-001  | Central   | P-01     | WO-100  | 250     | 50  | OK          |
| Screws   | L-002  | Central   | P-02     | WO-101  | 20      | 40  | Low         |
+----------------------------------------------------------------------------------+
| [Receive] [Consume] [Return] [Adjust] [Export]                                   |
+----------------------------------------------------------------------------------+
```

### 5.8 Proveedor

```text
+----------------------------------------------------------------------------------+
| Consumables > Providers > New Provider                                           |
+----------------------------------------------------------------------------------+
| Code* [______]  Name* [____________________________]  Tax ID [__________]         |
| Vendor [optional v]   Subcontractor [optional v]                                 |
| Contact [______________] Phone [___________] Email [________________]            |
| [Save] [Cancel]                                                                  |
+----------------------------------------------------------------------------------+
```

## 6. Validaciones de usabilidad

- Mensajes de error junto al campo y resumen superior.
- Confirmación antes de descontinuar, dar de baja, reasignar o reponer uniforme.
- Estados vacíos con acción sugerida.
- Formularios largos divididos por pestañas.
- DataTables con paginación, búsqueda y orden.
- Modo lectura para `is_read_only`.
- Responsive para "Mis activos" y consulta de fichas.
- Compatibilidad con Chrome, Edge y Firefox actuales.
- Costo nunca presente en HTML, JSON, PDF ni Excel sin `is_asset_cost_manager`.
