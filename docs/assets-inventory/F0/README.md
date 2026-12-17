# F0 · Inventario de Activos Fijos

**Rama:** `feature/asset-inventory`  
**Fase:** F0 · Análisis y diseño  
**Estado:** Documentación actualizada con las decisiones P-01, P-02, P-03, P-04, P-06 y P-13. Pendientes P-05, P-07 a P-12 y P-14 no bloquean el inicio de F1.  
**Fecha:** 2026-12-08

## Documentos

| Documento | Contenido |
|---|---|
| `01-alcance-y-decisiones.md` | Alcance, límites, integraciones, decisiones técnicas, supuestos, riesgos y criterios de salida |
| `02-modelo-datos.md` | Modelo entidad-relación, diccionario de datos, constraints, índices, migraciones y estados |
| `03-permisos-reglas-flujos.md` | Matriz de permisos, reglas por RF, flujos, navegación y wireframes |
| `04-backlog-rf-ac.md` | Backlog trazable RF/AC/tareas/pruebas, primer bloque DB y orden de implementación |
| `05-plan-pruebas-uat.md` | Estrategia de pruebas, datos, seguridad, integridad, rendimiento, compatibilidad y UAT |
| `06-pendientes-y-aprobacion.md` | Decisiones cerradas, pendientes no bloqueantes, dependencias externas y acta de cierre F0 |

## Decisiones cerradas

- **P-01:** no se agrega jerarquía a `Locations` ni alcance de localizaciones hijas. La localización es dato de asignación y reporte. Las bodegas son modelos independientes de `Locations`, relacionadas con activos y movimientos.
- **P-02:** se agrega un rol/permiso separado para ver y editar costo, asignable por los usuarios que ya administran roles.
- **P-03:** los uniformes se modelan como unidades individuales serializadas; cada prenda se asigna a un empleado. No se controlan como stock por cantidad.
- **P-04:** se crea el modelo nuevo `Provider`, con asociación opcional a `vendor` y/o `subcontractor`. Un mismo producto puede recibirse de distintos proveedores. Aplica al stock de materiales de instalación.
- **P-06:** endpoint Django en este repositorio + agente externo. Contrato `POST /assets/api/capture/` con token de usuario/dispositivo revocable.
- **P-15:** autoescaneo del equipo asignado desde My Assets (escritorio): ticket de un solo uso ligado a usuario + activo, script de Windows descargable y endpoint `POST /assets/api/self-scan/`. Solo equipos asignados al usuario; no crea activos ni toca inventario, costo o asignación. Usuarios solo móviles fuera de alcance por ahora. Habilitado por defecto; My Assets espera el resultado sin recargar.
- **P-16:** si el serial del equipo escaneado no coincide con el serial registrado, el escaneo se rechaza con un mensaje explícito que muestra ambos seriales. Debe reflejarse en la documentación y en los manuales de usuario.
- **P-13:** se usa `Employee.is_active=False` y el `termination_date` existente. En reportes se castea de forma segura a fecha; no se ejecuta data migration.

## Hallazgos relevantes

- La rama `feature/asset-inventory` existe y está alineada con `main`; todavía no hay app `assets`.
- `Locations` no tiene jerarquía; no se modificará para este módulo.
- Los roles son campos booleanos en `Employee`; el costo requiere un flag explícito adicional.
- `termination_date` es texto; se parsea solo en reportes, sin migración de datos.
- El agente local Windows/WMI-CIM es una dependencia externa; el backend expone el endpoint autenticado.
- No se recorta alcance: se cubren los 16 RF y 6 RNF del documento fuente.

## Pendientes no bloqueantes para F1

- P-05: documentos de vehículo con o sin archivos adjuntos.
- P-07: formato del número de inventario físico.
- P-08: bodegas iniciales.
- P-09: listado de uniformes a controlar.
- P-10: listado de vehículos a controlar.
- P-11: columnas y formatos exactos de reportes.
- P-12: estrategia de carga inicial.
- P-14: alcance del estado `maintenance`.

## Siguiente paso

La documentación F0 queda actualizada. El primer entregable de implementación es el bloque `DB-01` a `DB-07` definido en `04-backlog-rf-ac.md`.

Antes de guardar cambios de código o avanzar al siguiente bloque, se debe consultar al usuario, manteniendo la regla de no hacer commits ni cambios en Git sin autorización.
