# F0 · Pendientes de confirmación y aprobación

**Estado:** Decisiones P-01, P-02, P-03, P-04, P-06, P-07, P-13, P-15, P-16, P-17 y P-18 cerradas. Los pendientes P-05, P-08 a P-12 y P-14 no bloquean el inicio de F1.  
**Responsable de cierre:** cliente/área administrativa + líder técnico.  
**Fecha de actualización:** 2026-12-22.

## 1. Decisiones cerradas

| ID | Tema | Decisión aplicada |
|---|---|---|
| **P-01** | Jerarquía de localizaciones | No se agrega `Locations.parent` ni alcance de localizaciones hijas. El manager opera sobre su localización exacta. La localización es dato de asignación y reporte. Las bodegas son modelos independientes de `Locations` y se relacionan con activos/movimientos. |
| **P-02** | Permiso de costo | Se agrega `Employee.is_asset_cost_manager`. Lo asigna quien ya administra roles. No se concede automáticamente a administradores y no se ejecuta data migration. |
| **P-03** | Uniformes | Se modelan como unidades individuales serializadas: `Asset` + `UniformDetail` con `uniform_code` único. Cada prenda se asigna a un empleado mediante `AssetAssignment`. No se controla stock por cantidad. |
| **P-04** | Tercero de consumibles | Se crea el modelo nuevo `Provider`, con asociación opcional a `vendor` y/o `subcontractor`. El proveedor se registra por lote/movimiento. Un mismo producto puede recibirse de distintos proveedores. Aplica al stock de materiales de instalación. |
| **P-06** | Agente local | Endpoint Django en este repositorio + agente externo. `POST /assets/api/capture/` con token de usuario/dispositivo revocable. Payload sin `inventory_number` ni costo. La interfaz solo muestra estado/instrucciones; no ejecuta comandos remotos. |
| **P-15** | Autoescaneo del equipo asignado | Todo usuario con `Employee` activo puede escanear **solo** los computadores/tablets que tiene asignados, desde **My Assets** en la versión de escritorio. El botón "Scan this computer" emite un ticket de un solo uso (vence en 30 minutos, ligado a usuario + activo) y descarga un script de Windows que captura los datos por WMI/CIM y los envía a `POST /assets/api/self-scan/`. El servidor revalida la asignación y el serial; nunca crea activos ni modifica inventario, costo, estado, bodega o asignación. No reemplaza al agente de P-06. Los usuarios solo móviles quedan fuera de alcance por ahora (sin enlace en la app móvil). Funciona sobre HTTP; HTTPS es recomendado, no obligatorio (ver dependencias). Habilitado por defecto (`ASSETS_SELF_SCAN_ENABLED`, se apaga con `0`). My Assets espera el resultado sin recargar la página (consulta de estado cada 3 segundos). Detalle: `02-modelo-datos.md` §7.3–7.4 y `03-permisos-reglas-flujos.md` RF-05, RF-11 y flujo 3.11. |
| **P-16** | Mensaje de serial no coincidente | Si el serial que reporta el equipo escaneado no coincide con el serial registrado del activo, el autoescaneo se rechaza y se muestra un mensaje explícito que indica **ambos seriales** y qué hacer: ejecutar el escaneo en el equipo asignado o pedir a un administrador que revise el serial registrado. El mensaje aparece en la consola del script, en la espera de My Assets y en la auditoría (`denied`, código `serial_mismatch`). Un serial genérico tiene su propio mensaje (código `serial_generic`). Si el activo no tiene serial registrado, el autoescaneo también se rechaza (código `serial_missing`) y se pide a un administrador que registre el serial. **Debe reflejarse en la documentación funcional y en los manuales de usuario** (usuario final y administrador). Textos: `03-permisos-reglas-flujos.md` RF-05 (P-15/P-16) y `F5/manual-usuario-por-rol.md`. |
| **P-17** | Alta y traslado de equipos por escaneo | Todo usuario con `Employee` activo puede escanear un computador Windows desde **My Assets** (escritorio) con "Scan a computer", aunque el equipo no esté registrado. Recibe un ticket de un solo uso ligado al usuario, no a un activo. Antes de descargar acepta una advertencia: el equipo es propiedad de la empresa. La función es permanente, sin modo campaña, y se apaga con `ASSETS_SELF_SCAN_ENABLED`. Las tablets Android van en una fase siguiente. **Rechazos:** máquina virtual detectada por el script; serial genérico o vacío, porque no identifica el equipo; más de 3 computadores o tablets asignados a la persona. **Según el serial:** si no está registrado, se crea en la categoría `COMPUTER`, en la bodega central, con el tipo de equipo (laptop, escritorio, etc.) en la ficha técnica y sin número de inventario ("pendiente de código"), y se asigna a quien escanea. Si está registrado y sin asignar, se asigna directo. Si ya es del mismo usuario, actualiza la ficha como P-15. Si es de otro usuario (A), el escaneo muestra el nombre de A y pide confirmación; al confirmar, el equipo pasa a quien escanea en ese momento, también entre ubicaciones; A recibe un correo y puede disputar el traslado desde My Assets; un admin resuelve la disputa y puede revertirlo; mientras la disputa está abierta, el equipo no cambia de manos por escaneo, y si cambió por otra vía el admin solo puede cerrarla (`closed`) (Paulo, 2026-12-23). Si está retirado, descontinuado o en mantenimiento, se asigna igual y se avisa a los admins (excepción a RF-08 solo para el escaneo); un activo inactivo se trata igual y se reactiva (Paulo, 2026-12-23). **Ubicación:** se usa `Employee.Location`; si el usuario no la tiene, el equipo se asigna sin ubicación y queda "pendiente de ubicación", que resuelve un admin. **Periféricos:** los monitores y periféricos conectados se guardan como información del equipo escaneado, sin crearlos como activos. **Código de inventario:** un superadmin define en una pantalla de configuración si el código se genera solo y su formato (prefijo y largo del consecutivo, p. ej. `WC-00001`). Habilitado, el sistema genera el código al asignarlo; apagado, se digita a mano. Lo asignan los admins sobre cualquier equipo y los managers solo sobre equipos de su localización exacta. **Riesgo aceptado:** sin HTTPS, un ticket interceptado permitiría dar de alta un equipo o pedir un traslado. **Cambia:** D-05, la regla de P-15 "nunca crea activos", la regla de no asignar sin número de inventario, RF-08 y la matriz de permisos. Respuestas del cliente: `07-p17-respuestas-cliente.md`. |
| **P-18** | Inventario de software instalado | Los dos scripts de Windows, la captura de TI (P-06) y el autoescaneo (P-15), leen el software instalado de las claves `Uninstall` del registro (HKLM 64 y 32 bits y HKCU), sin componentes del sistema, parches ni duplicados, y lo envían en `software[]`. Se guarda en el modelo propio `ComputerSoftware`, para poder buscar y reportar por programa. Cada captura reemplaza la lista del equipo; sin el campo o si la lectura falla, se conserva la anterior. Más de 1500 programas rechaza la captura. **Lo ven solo** los admins (superadmin, admin, también con solo lectura, e `is_staff`) y el empleado que tiene el equipo asignado hoy; managers y supervisores no ven el de su localización. Se muestra en la pestaña "Software" del detalle de computadores y tablets. El historial y la auditoría guardan solo un resumen (hasta 50 nombres agregados y quitados), que History y el PDF técnico ocultan a quien no puede ver el software. Migración `0008`. Detalle: `02-modelo-datos.md` §4.7, §7.2 y §7.4, y `03-permisos-reglas-flujos.md` matriz, RF-04, RF-05 y RF-11. |
| **P-07** | Formato de inventario físico | Cerrada por P-17: con la generación automática habilitada, el formato lo define la pantalla de configuración (prefijo y largo del consecutivo); apagada, el código es texto libre único digitado a mano. |
| **P-13** | Fecha de baja del empleado | Se usa `is_active=False` y el `termination_date` existente. En reportes se castea de forma segura a fecha; si es inválido se muestra "sin fecha válida". No se agrega campo fecha ni se ejecuta data migration. |

## 2. Decisiones pendientes no bloqueantes

| ID | Tema | Propuesta actual | Fase en que se requiere |
|---|---|---|---|
| **P-05** | Documentos de vehículo | Guardar metadatos y vencimientos; archivos adjuntos opcionales si el cliente los solicita | Antes de cerrar RF-15 |
| **P-08** | Bodegas iniciales | Una central, una de descontinuados y subbodegas según operación | Antes de seeds/carga inicial |
| **P-09** | Uniformes a controlar | Listado de prendas, tallas, lotes y códigos individuales | Antes de F3/UAT |
| **P-10** | Vehículos a controlar | Listado de placas, documentos y responsables | Antes de F3/UAT |
| **P-11** | Reportes | Columnas y formatos exactos por reporte | Antes de F4/UAT |
| **P-12** | Carga inicial | Estrategia desde Excel/CSV, responsable y fecha | Antes de despliegue |
| **P-14** | Estado `maintenance` | Aplicar solo a vehículos o a todos los activos | Antes de F3 |

## 3. Supuestos validados

- [x] Los roles actuales de `Employee` son suficientes, con el flag adicional `is_asset_cost_manager`.
- [x] El costo no se concede automáticamente a Admin/Súper Admin; requiere el flag explícito.
- [x] El manager puede asignar, desasignar y reasignar dentro de su localización exacta, sin hijos.
- [x] El supervisor solo consulta/solicita; no asigna directamente.
- [x] El usuario final no puede editar inventario ni reasignar.
- [x] Los uniformes se controlan como unidades serializadas, no por cantidad.
- [x] Los vehículos se controlan por placa y VIN únicos.
- [x] Los consumibles de terceros no se deprecian.
- [x] Los consumibles usan `Provider` y pueden tener varios proveedores por material.
- [x] La interfaz será en inglés, como el panel actual.
- [x] Los reportes se exportan en PDF y Excel/CSV.
- [x] La bodega central y la de descontinuados se crean antes de la carga inicial.
- [x] No se implementa jerarquía de localizaciones.
- [x] `termination_date` se parsea en reportes, sin migración de datos.

## 4. Dependencias externas

| Dependencia | Responsable | Necesaria para | Fecha límite |
|---|---|---|---|
| Agente local Windows/WMI-CIM | TI / desarrollo externo | RF-05 | Antes de F4 |
| Listado de uniformes | Cliente | Datos semilla y UAT | Antes de F3 |
| Listado de vehículos | Cliente | Datos semilla y UAT | Antes de F3 |
| Catálogo/datos de proveedores | Cliente | RF-16 | Antes de F3 |
| Bodegas y localizaciones iniciales | Cliente | Seeds y asignaciones | Antes de F1 |
| Formatos de reporte | Cliente | F4/UAT | Antes de F4 |
| Acceso a staging y datos de prueba | TI | QA/UAT | Antes de F3 |
| HTTPS (certificado y dominio) en producción | TI | Recomendado para todo el sistema (login, sesión, tickets de P-15 y P-17 y lista de software de P-18); no bloquea P-15, P-17 ni P-18. El cliente confirmó que no habrá HTTPS (P-17) | Sin fecha; no bloqueante |

## 5. Acta de cierre de F0

| Ítem | Estado | Observación |
|---|---|---|
| Alcance y límites aprobados | Cerrado por decisión del cliente | Incluye P-01, P-02, P-03, P-04, P-06 y P-13 |
| Modelo de datos aprobado | Actualizado | Pendientes P-05, P-08 y P-14 no bloquean DB inicial |
| Reglas de negocio aprobadas | Actualizado | Sin jerarquía de localizaciones; uniformes serializados; proveedor por lote |
| Matriz de permisos aprobada | Actualizado | Costo con `is_asset_cost_manager`; manager por localización exacta |
| Backlog RF/AC aprobado | Actualizado | Incluye bloque DB-01 a DB-07 |
| Plan de pruebas aprobado | Actualizado | Incluye token de agente, uniformes serializados y múltiples proveedores |
| Contrato del agente aprobado | Cerrado | Endpoint, token, payload y respuesta definidos; el payload se amplió con `software[]` (P-18) |
| Alta y traslado por escaneo | Cerrado | P-17 cambia D-05, P-15 y la regla de asignar solo con número de inventario; cierra P-07 |
| Sin preguntas bloqueantes para F1 | Sí | Pendientes restantes son no bloqueantes |

**Aprobado por:** ______________________________  
**Cargo:** ______________________________  
**Fecha:** ______________________________

## 6. Siguiente paso al cerrar F0

1. La documentación F0 queda actualizada con las decisiones del cliente.
2. Iniciar el bloque `DB-01` a `DB-07` definido en `04-backlog-rf-ac.md`.
3. No hacer commits, push ni cambios en Git sin autorización.
4. Consultar al usuario antes de guardar cambios de código o avanzar al siguiente bloque.
5. Mantener los pendientes P-05, P-08 a P-12 y P-14 para las fases indicadas, sin bloquear F1.
