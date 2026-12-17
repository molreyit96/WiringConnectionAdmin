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
- **Dispositivos de captura**: crear dispositivo, copiar token mostrado una sola vez, revocar cuando corresponda.
- **Serial no coincidente en un autoescaneo (P-16)**: el rechazo queda en la auditoría del activo con el código `serial_mismatch` y ambos seriales. Verificar el serial del equipo físico (etiqueta o `(Get-CimInstance Win32_BIOS).SerialNumber`) y, si el registrado es incorrecto, corregirlo en la ficha del activo antes de que el usuario vuelva a escanear. Con el código `serial_missing`, registrar el serial del equipo en la ficha del activo.
- **Cost managers**: asignar/quitar flag de costo solo a empleados autorizados.

## 2. Manager

Permisos: ver y operar dentro de su localización exacta. Puede asignar/desasignar/reasignar y operar consumibles; no administra catálogos ni costos.

- Ver activos y asignaciones de su localización.
- Asignar activos disponibles solo dentro de su localización.
- Registrar consumibles/movimientos para proyectos/activos dentro de su alcance.
- No debe ver ni ejecutar acciones de costo, catálogos globales ni localizaciones ajenas.

## 3. Supervisor

Permisos: solo lectura de activos, asignaciones, uniformes, vehículos y consumibles.

- Consultar listados, fichas, historial y reportes visibles.
- No crear, editar, mover, asignar ni registrar consumos/ajustes.

## 4. Usuario final (empleado)

Permisos: solo `My Assets`.

- Entrar a `My Assets` y verificar activos/uniformes asignados.
- No ver costos, proveedores, inventario global ni activos de otros empleados.

### Escanear mi computador (P-15, en desarrollo)

Disponible en la versión de escritorio para computadores y tablets asignados al usuario.

1. Entrar a `My Assets` y presionar **Scan this computer** en la fila del equipo.
2. Se descarga `scan-<id>.cmd`. Si el navegador advierte que la descarga no es segura, elegir **Conservar**.
3. Ejecutar el archivo **en ese mismo equipo**. Si Windows muestra "Windows protegió su PC": **Más información → Ejecutar de todas formas**.
4. No recargar la página: `My Assets` muestra el resultado automáticamente.
5. El enlace vence a los 30 minutos y sirve una sola vez; si vence o falla, presionar el botón de nuevo.

**Serial no coincidente (P-16):** si aparece el mensaje *"The serial number of this computer (X) does not match the serial number registered for this asset (Y)…"*, el escaneo se ejecutó en un equipo distinto al asignado, o el serial registrado tiene un error. Ejecutarlo en el equipo asignado; si es el correcto, informar a un administrador ambos seriales para que revise el registro. Si el mensaje indica un serial genérico, o que el activo no tiene serial registrado (*"This asset has no registered serial number…"*), informar a un administrador.

## 5. Read-only / RRHH

Permisos: lectura de inventario según perfil; no operaciones de escritura.

- Revisar fichas, asignaciones e historial.
- Validar que botones de alta/edición/movimiento no estén disponibles.

## 6. Agente de captura

- Endpoint: `POST /assets/api/capture/` con token de dispositivo activo.
- Usar token emitido por `Capture devices`; un token revocado debe responder 401/403.
- El payload puede crear/actualizar ficha técnica según serial/asset; no modifica inventario ni costos.
- Si el agente no está disponible, usar carga manual.

## Casos de UAT recomendados por rol

- Admin: crear activo completo, mover, asignar, devolver, descontinuar, exportar reportes.
- Manager: asignar dentro de su localización y confirmar bloqueo fuera de alcance.
- Supervisor: confirmar solo lectura.
- Usuario final: confirmar solo `My Assets`.
- Admin sin costo: confirmar que no ve costos en pantalla ni exports.
- Admin con costo: confirmar costo visible solo en pantallas permitidas.
