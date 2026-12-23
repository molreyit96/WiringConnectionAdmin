# Wiring Connection Admin: avance

Bitácora para continuar entre sesiones. Entradas archivadas: [archivo 01](avance-archivo-01.md) (2026-12-16 a 2026-12-23).

## Estado actual

- Rama `feature/asset-inventory`; 19 commits (P-17, P-18 y la revisión visual) todavía no están en el remoto. El autoescaneo del equipo asignado (P-15/P-16) está implementado; falta su UAT.
- En curso: P-17, el alta y traslado de equipos por escaneo y el código de inventario posterior. La decisión está documentada en F0 `01`, `03`, `04` y `06`; P-07 quedó cerrada. El plan tiene 7 bloques (P17-1 a P17-7) en F0 `04` §4. P17-1 (modelo y migración `0009`), P17-2 (servicio de escaneo y migración `0010`), P17-3 (endpoint, vista de descarga y script `register-scan-1.0`) y P17-4 (My Assets: "Scan a computer", confirmación del traslado y "Dispute transfer"), P17-5 (correos, filtro "Scan alerts" y resolución de disputas, migración `0011`), P17-6 (configuración y asignación del código de inventario y ubicación pendiente, sin migración) y P17-7 (documentación y UAT) están hechos. P-17 queda completa en código y documentación; falta la prueba en Windows y en el navegador.
- Inventario de software (P-18): los 7 pasos están hechos (modelo, servidor, scripts, permiso de lectura, pestaña "Software", documentación y casos UAT). Falta la prueba manual en Windows y regenerar las guías `.docx`.
- Base local: se borró el equipo DEMO-PC (activo 20, serial B5DFP93) con todo su historial, para probar más adelante el alta por escaneo de P-17.
- Las migraciones `0011` y `0012` (estado `closed` de los traslados) ya están aplicadas en la base local.
- Con una disputa abierta, el equipo ya no cambia de manos por escaneo, y las disputas de equipos que cambiaron de manos se cierran con "Close dispute". Un traslado cuyo equipo ya cambió de manos no se puede disputar (entradas del 2026-12-23).
- La captura envía marca y modelo (solo llenan campos vacíos) y la ficha y su PDF muestran tipo de equipo y periféricos (entrada del 2026-12-23).
- Los 5 modales de My Assets tienen el formato estándar del sistema y se revisó la consistencia visual de los 33 templates de `assets` (entradas del 2026-12-23).
- Siguiente: prueba manual en Windows de P-15, P-17 y P-18 con el checklist (UAT-45 a UAT-86), y después regenerar las guías `.docx`.

## Pendientes

- **Claude, guías `.docx` (P-17 y P-18):** regenerar los 8 `.docx` de `docs/guias/assets/` y tomar capturas de la pestaña "Software" y de las pantallas de P-17 (tarjeta "Scan a computer", confirmación, "Transferred from you", resolución de disputas, "Inventory Codes"). Hace falta instalar la skill `guia-usuario` del zip; los `.md` ya están al día.
- **Prueba manual en Windows y en el navegador (P-15, P-17 y P-18):** una sola sesión con UAT-45 a UAT-86 de `docs/assets-inventory/F5/uat-checklist.csv`, incluidos "Cancel scan", el software (UAT-63 a UAT-68) y el escaneo de P-17 de punta a punta desde el botón de My Assets (no a mano), con la confirmación del traslado y la disputa con dos usuarios. Usar archivos `.cmd` descargados de nuevo (`self-scan-1.2`, `register-scan-1.1`, `it-capture-1.2`). La pantalla de P17-4 no se ha visto en un navegador: las pruebas no ejecutan el JavaScript (solo se revisó su sintaxis). Falta probar el envío al servidor y la detección de máquina virtual en una VM real; la lectura en seco ya se probó en su laptop. De P17-5 falta ver en el navegador el filtro "Scan alerts", "Mark reviewed" y la pantalla de resolución, y comprobar que los correos llegan por Brevo (las pruebas lo simulan). De P17-6 falta ver en el navegador la pantalla "Inventory Codes", el botón o campo del código en la ficha y el selector de ubicación pendiente. De la revisión visual del 2026-12-23 falta ver los botones "Close" de consumibles, los badges "Closed" y "Pending location" y el pie de los modales de My Assets.
- **Por decidir:** qué hacer con `claude-code-skills-diseno-manual.zip` (contiene las skills `guia-usuario` y `revisar-diseno`; no va a git).
- **Por revisar:** `docker-compose-deploy copy.yml` está en git y parece una copia suelta.
- **Cliente, no bloqueantes:** P-05, P-08 a P-12 y P-14 en `docs/assets-inventory/F0/06-pendientes-y-aprobacion.md`.

# Entradas

La más reciente va arriba.

## 2026-12-23 · P-17: no disputar un traslado cuyo equipo ya cambió de manos

- **Paso:** en la prueba de Paulo, A recuperó el equipo con un escaneo y My Assets le seguía ofreciendo "Dispute transfer" sobre el traslado a B. No había disputa abierta (los dos traslados estaban `completed`); la opción de disputar se confundía con una disputa.
- **Qué se hizo:**
  - `AssetTransfer.changed_hands()` y `can_be_disputed` exige que la asignación de destino siga abierta. `dispute_transfer` bloquea esa asignación y rechaza con `transfer_changed`, auditado como `denied`.
  - `transfers_from_employee` ya no lista los traslados `completed` cuyo equipo cambió de manos; si no queda ninguno, My Assets oculta "Transferred from you". Los disputados o resueltos se siguen listando con su resultado. `transfer_for_resolution` usa el método del modelo en vez de su propio cálculo.
  - Pruebas: 4 nuevas en `DisputedTransferScanTests` (2 fallaban antes del cambio). Proyecto completo, 569 OK.
- **Decisiones (Paulo):** "Computer not in your list?" se queda siempre visible (es la entrada de P-17); el traslado sin acción ni resultado no se muestra.
- **Archivos:** `app/assets/models.py`, `services.py`, `selectors.py`, `tests_register_scan.py`; `app/templates/assets/my_assets.html`; F0 `03`; `docs/contexto/assets.md`; UAT-86 en `F5/uat-checklist.csv`; este archivo.
- **Siguiente:** repetir el escenario en el navegador (UAT-86).

## 2026-12-23 · P-17: escaneo con disputa abierta

- **Paso:** corrección de un caso de la prueba manual. A escaneó y se quedó el equipo, B lo escaneó y se lo trasladó, A disputó y volvió a escanear: el equipo regresó a A y la disputa quedó abierta sin salida ("Revert" la rechazaba y "Confirm" la marcaba a favor de B).
- **Qué se hizo:**
  - `services`: con una disputa abierta, el escaneo no traslada ni asigna el equipo (`transfer_disputed`, 409, auditado como `denied`); se revisa en `_register_scan_decision` y otra vez en `_apply_transfer`. Quien tiene el equipo puede seguir escaneándolo para actualizar la ficha.
  - `resolve_transfer`: decisión nueva `close`, solo si el equipo ya no está en la asignación del traslado (si no, `transfer_not_changed`); "Confirm" se rechaza si el equipo cambió de manos (`transfer_changed`).
  - Estado nuevo `closed` en `AssetTransfer` (migración `0012_p17_transfer_closed`, solo `choices`). Correo a ambas personas al cerrar, mensaje en My Assets y pantalla de resolución con solo "Close dispute" cuando el equipo cambió de manos (`selectors.transfer_for_resolution` agrega `changed_hands`).
  - Pruebas: clase nueva `DisputedTransferScanTests` (8 pruebas, 6 fallaban antes del cambio). Proyecto completo, 565 OK.
- **Archivos:** `app/assets/services.py`, `models.py`, `selectors.py`, `views.py`, `notifications.py`, `migrations/0012_p17_transfer_closed.py`, `tests_register_scan.py`; `app/templates/assets/transfer_resolve.html`, `my_assets.html`; F0 `01`, `03`, `06`; `docs/contexto/assets.md`; UAT-86 en `F5/uat-checklist.csv`; este archivo.
- **Decisiones (Paulo):** bloquear el traslado por escaneo mientras haya una disputa abierta, en lugar de resolverla sola, para que el admin siga decidiendo y no haya ida y vuelta; estado nuevo `closed` con migración.
- **Siguiente:** en la base local, cerrar desde "Resolve dispute" la disputa que quedó abierta en la prueba y repetir el escenario (UAT-86).
