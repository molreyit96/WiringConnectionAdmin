# Wiring Connection Admin: avance

Bitácora para continuar entre sesiones. Las entradas archivadas estarán en `docs/avance-archivo-NN.md`.

## Estado actual

- Rama `feature/asset-inventory`, al día con el remoto. El autoescaneo del equipo asignado (P-15/P-16) está implementado; falta su UAT.
- En curso: P-17, que es el alta y traslado de equipos por escaneo y el código de inventario posterior. Las 26 respuestas del cliente están en `docs/assets-inventory/F0/07-p17-respuestas-cliente.md`, todas cerradas.
- El inventario de software se trabaja en otra sesión.
- Siguiente: documentar P-17 en F0, cerrar P-07 y armar el plan por bloques.

## Pendientes

- **Usuario:** definiciones del inventario de software (en otra sesión).
- **Claude, P-17:** documentar la decisión en `01` y `06` de F0, ajustar P-15, D-05, la regla de asignación y la matriz de permisos, cerrar P-07 y armar el plan por bloques.
- **Prueba manual:** flujo "Cancel scan" del autoescaneo en Windows.
- **UAT en staging:** UAT-45 a UAT-57 (autoescaneo).
- **Por decidir:** qué hacer con `claude-code-skills-diseno-manual.zip` (contiene las skills `guia-usuario` y `revisar-diseno`; no va a git).
- **Por revisar:** `docker-compose-deploy copy.yml` está en git y parece una copia suelta.
- **Cliente, no bloqueantes:** P-05, P-08 a P-12 y P-14 en `docs/assets-inventory/F0/06-pendientes-y-aprobacion.md`.

# Entradas

La más reciente va arriba.

## 2026-12-22 · Respuestas del cliente a P-17

- Se anotaron las 26 respuestas en `docs/assets-inventory/F0/07-p17-respuestas-cliente.md`. Nada implementado.
- **Lo principal:** la función queda permanente, sin modo campaña. No habrá HTTPS. Solo equipos Windows por ahora, y tablets Android en una fase siguiente. Se avisa a A por correo y A puede disputar el traslado, que resuelve un admin. Máximo 3 equipos por persona. Se agrega una advertencia de que el equipo es propiedad de la empresa. Si el usuario no tiene ubicación, el equipo se asigna marcado como pendiente de ubicación. El código de inventario se genera solo si está habilitado en configuración, con un formato configurable; si no, se digita a mano. Lo asignan managers y admins.
- **Seeds:** hay una sola categoría `COMPUTER`; el tipo de equipo necesitaría un campo nuevo en `ComputerAssetDetail`.
- **Puntos cerrados en la misma sesión:** se rechaza el escaneo desde una máquina virtual; el script no se firma por ahora; se capturan monitores y periféricos como información del equipo, sin crearlos como activos; se usa la categoría `COMPUTER` con el tipo de equipo como característica (campo nuevo en `ComputerAssetDetail`).
- **Archivos:** `docs/assets-inventory/F0/07-p17-respuestas-cliente.md` y `docs/avance.md`.
- **Siguiente:** documentar P-17 en F0 y armar el plan por bloques.

## 2026-12-22 · Onboarding, análisis de P-17 y guías de usuario

- **P-17:** análisis del requerimiento del cliente. Los usuarios escanean su computadora para levantar el inventario desde cero. Si el equipo no existe, se crea y queda asignado a quien escanea. Si es de otro, se pide confirmación para el traslado a su tarjeta de responsabilidad. El código de inventario se asigna después, desde el sistema. Choca con P-15, D-05, la regla de asignar solo con número de inventario y la matriz de permisos. Propuesta: código pendiente al escanear y generación de códigos en lote por un admin. 26 preguntas abiertas para el cliente. Nada implementado.
- **Guías:** commit `409def8`, con las guías por rol en español e inglés en `docs/guias/assets/` (md, docx y capturas). Ya está en el remoto.
- **Flujo de sesiones de Claude Code:**
  - se fusionó `CLAUDE.md`, que sigue fuera de git;
  - se crearon `docs/especificacion.md` (índice hacia `docs/contexto/` y F0) y esta bitácora.
  - Se corrigió en `CLAUDE.md` la regla de facturación: usa solo el snapshot `emp_rate` y factura 0 si falta (`app/workOrder/views.py`, `_billing_rate`).
- **Fuera del repo:** en el CLAUDE.md global se agregaron Conventional Commits en el idioma de cada repo y el idioma de cada CLAUDE.md; `onboard.md` ahora propone commits con esa convención.
- **Siguiente:** recibir las respuestas de P-17.

## 2026-12-16 a 2026-12-18 · Ajustes del módulo assets

Resumen tomado de `git log`, sin bitácora en su momento:

- **Captura por agente:** borradores marcados para revisión, script de captura para TI y vencimiento y renovación de tokens (`ef25ae1`, `583a3ba`, `bf17f84`, `91e7da2`).
- **Permisos y auditoría:**
  - auditoría y versión al editar (`a2541f6`, `3cfe67c`);
  - quién puede otorgar el permiso de costo (`5a29f94`);
  - managers limitados a su ubicación (`e26a58c`);
  - solo lectura sin costo (`b261b53`, `249866e`).
- **Interfaz:** diseño del dashboard aplicado a todo el módulo, tablas compactas, paginación a 10 filas y errores de formulario bajo su campo (`9c2283c`, `5a6f860`, `1cae54c`, `779db6a`).
- **Rendimiento:** búsqueda de órdenes bajo demanda en la recepción de consumibles (`de7d5d8`, `56266a8`).

## 2026-12-16 · Autoescaneo del equipo asignado (P-15/P-16)

- Se implementó en 5 bloques, cada uno aprobado por el usuario:
  1. modelo `CaptureTicket`, migración `0004`, ajuste `ASSETS_SELF_SCAN_ENABLED` y pruebas en `app/assets/tests_self_scan.py`;
  2. servicios (`75d225b`);
  3. vistas, script de Windows y consulta de estado en My Assets (`6242b81`);
  4. prueba manual en Windows: éxito y serial distinto verificados. Cambios extra: modales de resultado, redirección a la pestaña técnica a los 10 s y un solo ticket pendiente por usuario y activo, con "Cancel scan" (`b9ed06a`);
  5. documentación (`f8b0e73`); los archivos de `docs/contexto/` van en `ac95e16`.
- **Decisiones:**
  - **Alcance:** solo equipos asignados al usuario, sin crear activos. El botón está solo en My Assets de escritorio; los usuarios solo móviles quedan fuera por ahora.
  - **Ticket:** de 30 minutos y de un solo uso, consumido aunque haya rechazo; máximo 10 por hora. Los usuarios de solo lectura pueden escanear lo suyo.
  - **Configuración:** el ajuste viene encendido por defecto; funciona sobre HTTP (HTTPS es recomendado, no obligatorio); My Assets consulta el estado cada 3 s.
  - **Activo sin serial registrado:** se rechaza (`serial_missing`).
- **Pendiente:** prueba manual de "Cancel scan" y UAT-45 a UAT-57 en staging. El usuario `selfscan_test` y el activo 17 solo existen en la base local.
