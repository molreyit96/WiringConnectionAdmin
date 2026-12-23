# Wiring Connection Admin: avance

Bitácora para continuar entre sesiones. Entradas archivadas: [archivo 01](avance-archivo-01.md) (2026-12-16 a 2026-12-23).

## Estado actual

- Rama `feature/asset-inventory`, al día con el remoto (`e7974b0`, subida el 2026-12-23): Dockerfile reordenado y arreglo de los `import turtle` (entrada del 2026-12-23). El autoescaneo del equipo asignado (P-15/P-16) está implementado; falta su UAT.
- En curso: P-17, el alta y traslado de equipos por escaneo y el código de inventario posterior. La decisión está documentada en F0 `01`, `03`, `04` y `06`; P-07 quedó cerrada. El plan tiene 7 bloques (P17-1 a P17-7) en F0 `04` §4. P17-1 (modelo y migración `0009`), P17-2 (servicio de escaneo y migración `0010`), P17-3 (endpoint, vista de descarga y script `register-scan-1.0`) y P17-4 (My Assets: "Scan a computer", confirmación del traslado y "Dispute transfer"), P17-5 (correos, filtro "Scan alerts" y resolución de disputas, migración `0011`), P17-6 (configuración y asignación del código de inventario y ubicación pendiente, sin migración) y P17-7 (documentación y UAT) están hechos. P-17 queda completa en código y documentación; falta la prueba en Windows y en el navegador.
- Inventario de software (P-18): los 7 pasos están hechos (modelo, servidor, scripts, permiso de lectura, pestaña "Software", documentación y casos UAT). Falta la prueba manual en Windows.
- Base local: el serial B5DFP93 (la laptop de Paulo) es hoy el activo 43 "PAULO", asignado a `pismalej` en Gardena. Para probar el alta por escaneo de P-17 (UAT-72) hay que liberar ese serial primero.
- Las migraciones `0011` y `0012` (estado `closed` de los traslados) ya están aplicadas en la base local.
- Con una disputa abierta, el equipo ya no cambia de manos por escaneo, y las disputas de equipos que cambiaron de manos se cierran con "Close dispute". Un traslado cuyo equipo ya cambió de manos no se puede disputar (entradas del 2026-12-23).
- La captura envía marca y modelo (solo llenan campos vacíos) y la ficha y su PDF muestran tipo de equipo y periféricos (entrada del 2026-12-23).
- Los 5 modales de My Assets tienen el formato estándar del sistema y se revisó la consistencia visual de los 33 templates de `assets` (entradas del 2026-12-23).
- Las 8 guías `.docx` de `docs/guias/assets/` y sus PDF están en `C:\General Projects\Wiring Connection\Asset-Inventory\User Guide`. Los PDF se generan con `docs/guias/generar-pdf.sh` (entrada del 2026-12-23).
- Siguiente: prueba manual en Windows de P-15, P-17 y P-18 con el checklist (UAT-45 a UAT-86).

## Pendientes

- **Paulo, guías:** revisar los 8 PDF (solo se vio a fondo la del supervisor). El script que genera los `.docx` no está en el repo (`docx` de npm en el scratchpad); si se quieren regenerar, hay que decidir si se guarda.
- **Prueba manual en Windows y en el navegador (P-15, P-17 y P-18):** una sola sesión con UAT-45 a UAT-86 de `docs/assets-inventory/F5/uat-checklist.csv`, incluidos "Cancel scan", el software (UAT-63 a UAT-68) y el escaneo de P-17 de punta a punta desde el botón de My Assets (no a mano), con la confirmación del traslado y la disputa con dos usuarios. Usar archivos `.cmd` descargados de nuevo (`self-scan-1.2`, `register-scan-1.1`, `it-capture-1.2`). La pantalla de P17-4 no se ha visto en un navegador: las pruebas no ejecutan el JavaScript (solo se revisó su sintaxis). Falta probar el envío al servidor y la detección de máquina virtual en una VM real; la lectura en seco ya se probó en su laptop. De P17-5 falta ver en el navegador el filtro "Scan alerts", "Mark reviewed" y la pantalla de resolución, y comprobar que los correos llegan por Brevo (las pruebas lo simulan). De P17-6 falta ver en el navegador la pantalla "Inventory Codes", el botón o campo del código en la ficha y el selector de ubicación pendiente. De la revisión visual del 2026-12-23 falta ver los botones "Close" de consumibles, los badges "Closed" y "Pending location" y el pie de los modales de My Assets.
- **Cliente, no bloqueantes:** P-05, P-08 a P-12 y P-14 en `docs/assets-inventory/F0/06-pendientes-y-aprobacion.md`.

# Entradas

La más reciente va arriba.

## 2026-12-23 · Guías en PDF

- **Paso:** dejar las guías en la carpeta de Windows del proyecto y sacarlas también en PDF.
- **Qué se hizo:**
  - Los 8 `.docx` se copiaron a `C:\General Projects\Wiring Connection\Asset-Inventory\User Guide`. Reemplazaron las 4 versiones en inglés del 2026-12-18 y se borró el `guide-employee.pdf` viejo.
  - No hay Word de escritorio ni LibreOffice en el equipo, y sin sudo no se puede instalar. Se extrajo el paquete oficial de LibreOffice 26.8 en `~/.local-lo/official/`. Las librerías que le faltan salen de los paquetes de Ubuntu extraídos en `~/.local-lo/root/`. El LibreOffice de Ubuntu extraído no arranca fuera de `/usr/lib`.
  - `docs/guias/convertir_pdf.py` abre cada `.docx`, actualiza el índice (con números de página y sin el título "Contenido"/"Contents") y exporta a PDF. `docs/guias/generar-pdf.sh` prepara las rutas y lo corre. Se generaron los 8 PDF: administrador 45 páginas, gerente 33, empleado 21 y supervisor 15, cada guía en español y en inglés.
  - Pruebas: proyecto completo, 571 OK (el paso no tocó código).
- **Archivos:** `docs/guias/convertir_pdf.py`, `docs/guias/generar-pdf.sh`; este archivo. Los PDF no se suben al repo; están en la carpeta de Windows.
- **Decisión:** los scripts van en `docs/guias/` y no en `scripts/`, porque `scripts/` se copia a la imagen de Docker.
- **Siguiente:** prueba manual (UAT-45 a UAT-86).

## 2026-12-23 · Build de la imagen más rápido

- **Paso:** el build del contenedor tardaba ~2 min con cualquier cambio de código.
- **Qué se hizo:**
  - `Dockerfile`: primero `requirements.txt` y la instalación de dependencias, luego `scripts/` y al final `app/`. Un cambio de código reconstruye en ~3 s en vez de ~2 min. Se quitaron `pip install tk` y `apk add tk`, y se corrigió `PYTHONBUFERED` → `PYTHONUNBUFFERED`.
  - `.dockerignore`: excluye `.env` (antes entraba al contexto, porque `.env/` solo cubre carpetas), los dumps, `data/`, `docs/`, `.claude/`, `.superpowers/` y `__pycache__`. El contexto bajó de ~70 MB a 12 MB.
  - Sin `tk` la aplicación no arrancaba: `authentication/urls.py` y `mobile/urls.py` tenían `from turtle import home`, un autoimport sin uso que carga `tkinter`. Se borraron. Pruebas: proyecto completo, 571 OK.
- **Archivos:** `Dockerfile`, `.dockerignore`, `app/authentication/urls.py`, `app/mobile/urls.py`; este archivo.
- **Decisión:** la imagen ya no instala `tk`; nada del código lo usa.
- **Siguiente:** prueba manual (UAT-45 a UAT-86).

## 2026-12-23 · Ficha técnica legible y filtro Review completo

- **Paso:** dos defectos vistos en las capturas de las guías, que también veían los usuarios.
- **Qué se hizo:**
  - En la ficha técnica de solo lectura y en su PDF, **Disks** muestra cada disco como "Modelo (N GB)" y **MAC addresses** las separa por comas, en vez de la lista guardada (`ComputerAssetDetail.disk_labels()` y `mac_addresses_text()`). El formulario del administrador sigue mostrando el JSON, que es lo que se edita.
  - En el listado de Assets, el filtro **Review** toma el ancho de su opción más larga (`col-md-auto`), como **Status**.
  - Pruebas: 3 nuevas (ficha, PDF y filtro) que fallaban antes del cambio. Proyecto completo, 571 OK.
  - Capturas otra vez: `empleado-06`, `empleado-07`, `manager-02`, `supervisor-02` y `supervisor-04`; `.docx` regenerados del empleado, gerente y supervisor.
- **Archivos:** `app/assets/models.py`, `reports.py`, `tests_brand_model.py`, `tests_register_scan.py`; `app/templates/assets/asset_detail.html`, `asset_list.html`; las 5 capturas y 6 `.docx` de `docs/guias/assets/`; este archivo.
- **Siguiente:** prueba manual (UAT-45 a UAT-86).

## 2026-12-23 · Las 8 guías del inventario y sus capturas (P-17, P-18)

- **Paso:** guías al día con las reglas de disputa y el software, todas las capturas tomadas otra vez y los 8 `.docx` regenerados (empleado, administrador, gerente y supervisor; español e inglés).
- **Qué se hizo:**
  - `.md`: empleado, tarea 5 (error *This computer has an open transfer dispute…*) y tarea 6 (traslado que cambió de manos, escaneo bloqueado con la disputa abierta, disputa cerrada); administrador, tarea 23 (**CLOSE DISPUTE**, reglas y tabla de errores).
  - Capturas a 1440 × 900 con usuarios y activos UAT: las 7 del empleado otra vez y 5 nuevas (08 a 12: "Scan a computer", confirmación, "Transferred from you", disputa y disputa enviada); del administrador, el dashboard otra vez y 5 nuevas (29 a 33: "Scan alerts", aviso en la ficha, resolución, traslado revertido e "Inventory Codes"). En las del empleado se ocultaron las filas del equipo de prueba PAULO, que tiene nombres reales.
  - Para las capturas se simuló el escaneo con los servicios (tickets y envíos de `uat.user` y `uat.supervisor`) y se dejó todo como estaba: la tableta de UAT Supervisor no se trasladó ("Decline") y la laptop de UAT Final User volvió a su dueño con "Revert transfer". Quedan en la base local los tickets, el traslado revertido y su auditoría.
  - Segunda vuelta: todas las capturas otra vez a 1440 × 900 (empleado 01 a 14, administrador 01 a 36, gerente 01 a 04 y 06 a 27, supervisor 01 a 10). Nuevas y enlazadas: `empleado-13-software`, `empleado-14-dispute-closed`, `admin-34-close-dispute`, `admin-35-dispute-closed` y `admin-36-software`. Los tokens de "Capture devices" salen tapados.
  - `.md` de gerente y supervisor: en "My Assets", cómo disputar un traslado desde **Transferred from you**, con referencia a la guía del empleado.
  - Datos locales cambiados para las capturas (solo UAT): traslado 4 creado y cerrado con "Close dispute" (la laptop de UAT Final User sigue con él); dispositivos de captura 10 y 11 creados y revocados, y el 9 renovado y revocado de nuevo; la laptop 21 y el vehículo 32 se entregaron y devolvieron (quedan Available en Central Warehouse); el activo 41 se marcó como borrador y se restauró. No se registraron recepciones, consumos ni ajustes de consumibles: esos formularios solo se llenaron.
  - `.docx` nuevos con portada, índice (Word pide actualizar los campos al abrir), encabezado, "Página X de Y", tablas y capturas con pie. Pasan la validación del formato; no se vieron renderizados porque no hay LibreOffice.
- **Archivos:** los 8 `.md` y `.docx` de `docs/guias/assets/` e `img/empleado/` (14), `img/administrador/` (36), `img/manager/` (26) e `img/supervisor/` (10); este archivo.
- **Siguiente:** abrir los `.docx` en Word para revisarlos; luego la prueba manual (UAT-45 a UAT-86).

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
