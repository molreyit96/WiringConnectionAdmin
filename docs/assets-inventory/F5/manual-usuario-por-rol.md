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
