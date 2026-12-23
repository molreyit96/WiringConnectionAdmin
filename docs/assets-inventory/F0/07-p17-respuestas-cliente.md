# P-17: respuestas del cliente

**Fecha:** 2026-12-22  
**Tema:** alta y traslado de equipos por escaneo, y código de inventario posterior.  
**Estado:** todas las preguntas tienen respuesta. P-17 está documentada como decisión en `01`, `03`, `04` y `06` (2026-12-22).

Las preguntas salen del análisis del 2026-12-22 (ver `docs/avance.md`).

## Contexto

| # | Pregunta | Respuesta |
|---|---|---|
| 1 | ¿"EU" es Estados Unidos o Europa? | Estados Unidos. No aplica el RGPD. |
| 2 | ¿Usan Active Directory, Entra ID, Intune, SCCM u otro RMM? | No definido. No se toma en cuenta por ahora. |
| 3 | ¿Todos los equipos son Windows? ¿Hay Mac? | Solo equipos Windows. Las tablets Android van en una fase siguiente. |
| 4 | ¿Hay escritorio remoto, Citrix o VDI? | No lo definió el cliente. Se entiende que usan VMware. Decisión: se rechaza el escaneo si el script detecta una máquina virtual. |
| 5 | ¿Se puede poner HTTPS antes de la campaña? | No. |
| 6 | ¿Seguridad de TI permite ejecutar `.cmd` y PowerShell? ¿Se puede firmar el script? | Sí permite ejecutarlo. Por ahora el script no se firma. |

## Alcance

| # | Pregunta | Respuesta |
|---|---|---|
| 7 | ¿Solo computadoras y tablets, o también monitores y periféricos? | Solo se dan de alta computadoras (y luego tablets). El script captura los monitores y periféricos conectados como información del equipo escaneado, sin crearlos como activos. |
| 8 | ¿Cuántos empleados con computadora no tienen usuario? ¿Los usuarios solo móviles tienen computadora? | Todos tienen un usuario acorde al dispositivo asignado. |
| 9 | ¿La función queda para siempre o solo durante una campaña? | Queda habilitada para siempre. No hay modo campaña. |

## Tarjeta de responsabilidad

| # | Pregunta | Respuesta |
|---|---|---|
| 10 | ¿Qué es la tarjeta de responsabilidad? | Es la lista de My Assets. No hay un documento firmado. |
| 11 | Si es un documento firmado, ¿el traslado requiere firma? | No aplica. |

## Traslado

| # | Pregunta | Respuesta |
|---|---|---|
| 12 | ¿Se le avisa a A por correo cuando B se lleva su equipo? | Sí. |
| 13 | ¿A puede disputar el traslado? ¿Quién lo resuelve? | Sí. Lo resuelve un admin. |
| 14 | ¿Se le puede mostrar a B el nombre de A? | Sí. |
| 15 | ¿Se permite el traslado entre ubicaciones distintas? | Sí. |
| 16 | ¿Equipos compartidos, préstamos y TI se manejan aparte? | No. Se aceptan los traslados que generen. |

## Casos del alta

| # | Pregunta | Respuesta |
|---|---|---|
| 17 | Si el equipo existe y nadie lo tiene asignado, ¿se asigna directo? | Se asigna directo. |
| 18 | Si está retirado, descontinuado o en mantenimiento, ¿se rechaza o se avisa? | Se avisa a un admin. |
| 19 | ¿Cuántos equipos puede tener una persona como máximo? | 3. |
| 20 | ¿Se permiten equipos personales? ¿Se pregunta si es de la empresa? | Se escanea todo. Se agrega una advertencia: al escanear, el usuario acepta que el equipo es propiedad de la empresa. |
| 21 | Si el usuario no tiene ubicación o tiene varias, ¿qué ubicación lleva el equipo? | Se asigna sin ubicación y se marca como "pendiente de ubicación", igual que se hace con el número de inventario. |
| 22 | ¿Qué categorías existen? ¿Basta con separar Laptop y Escritorio? | Se arranca con las categorías de los seeds. Se usa la categoría `COMPUTER` y el tipo de equipo (laptop, escritorio, etc.) va como característica en la ficha técnica. |

## Código de inventario

| # | Pregunta | Respuesta |
|---|---|---|
| 23 | ¿Aprueban que el sistema genere el código, cambiando D-05? | Sí, con una opción en configuración. Si está habilitada, el código se genera solo con la estructura definida allí. Si está deshabilitada, se digita a mano. |
| 24 | ¿Qué formato quieren? | Configurable. |
| 25 | ¿Habrá etiquetas físicas? ¿Quién las imprime y pega? | No definido. Fuera de este alcance. |
| 26 | ¿Quién asigna los códigos? | Managers y admins, por ahora. |

## Hallazgos para el diseño

- **Seeds (pregunta 22):** `assets/migrations/0003_seed_catalogs.py` crea una sola categoría `COMPUTER` ("Computers"), sin separar laptop y escritorio. `ComputerAssetDetail` no tiene un campo para el tipo de equipo, así que haría falta uno nuevo (por ejemplo, el tipo de chasis que reporta Windows).
- **Ubicación (pregunta 21):** hoy una asignación exige una ubicación activa. Asignar sin ubicación requiere una excepción a esa regla.
- **Choques con decisiones cerradas:** P-15 (el autoescaneo no crea activos), D-05 (el código no se genera solo), la regla de no asignar sin número de inventario y la matriz de permisos. Se ajustan al documentar P-17.
- **Sin HTTPS (pregunta 5):** un token interceptado permitiría crear activos y pedir traslados. Conviene dejar este riesgo explícito en la decisión P-17.
