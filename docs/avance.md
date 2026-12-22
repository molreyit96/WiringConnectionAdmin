# Wiring Connection Admin: avance

Bitácora para continuar entre sesiones. Las entradas archivadas estarán en `docs/avance-archivo-NN.md`.

## Estado actual

- Rama `feature/asset-inventory`, al día con el remoto. El autoescaneo del equipo asignado (P-15/P-16) está implementado; falta su UAT.
- En curso: análisis de P-17, que es el alta y traslado de equipos por escaneo para levantar el inventario inicial y el código de inventario posterior. Ya existe la propuesta de flujo; faltan las 26 respuestas del cliente.
- Siguiente: cerrar P-17 (y P-07, formato del número de inventario) con esas respuestas. Después, las definiciones del inventario de software.

## Pendientes

- **Usuario:** entregar las 26 respuestas de P-17 y las definiciones del inventario de software.
- **Claude, con las respuestas:** documentar P-17 en F0, cerrar P-07 y armar el plan por bloques.
- **Prueba manual:** flujo "Cancel scan" del autoescaneo en Windows.
- **UAT en staging:** UAT-45 a UAT-57 (autoescaneo).
- **Commit aparte:** `docs/contexto/assets.md` tiene un cambio sin commit, la descripción de los estilos comunes del módulo.
- **Por decidir:** qué hacer con `claude-code-skills-diseno-manual.zip` (contiene las skills `guia-usuario` y `revisar-diseno`; no va a git).
- **Por revisar:** `docker-compose-deploy copy.yml` está en git y parece una copia suelta.
- **Cliente, no bloqueantes:** P-05, P-08 a P-12 y P-14 en `docs/assets-inventory/F0/06-pendientes-y-aprobacion.md`.

# Entradas

La más reciente va arriba.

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
