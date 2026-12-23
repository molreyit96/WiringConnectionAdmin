# F0 · Alcance, decisiones y supuestos

**Proyecto:** Inventario de Activos Fijos  
**Documento fuente:** `DOC-ACT-REQ-001` v1.0, noviembre 2026  
**Rama de trabajo:** `feature/asset-inventory`  
**Fase:** F0 · Análisis y diseño  
**Estado:** Decisiones principales cerradas; documentación actualizada para cierre formal  
**Fecha:** 2026-12-08; actualizado el 2026-12-22 con P-17

## 1. Objetivo de F0

Cerrar las definiciones funcionales y técnicas necesarias para iniciar F1 sin reabrir el alcance durante la implementación. Al finalizar F0 deben quedar aprobados:

- Alcance y límites del módulo.
- Modelo conceptual y diccionario de datos.
- Reglas de negocio y máquina de estados.
- Matriz de permisos y confidencialidad del costo.
- Backlog trazable por RF, criterio de aceptación y prueba.
- Flujos de usuario y wireframes funcionales.
- Plan de pruebas y criterios de aceptación.
- Decisiones pendientes del cliente y dependencias externas.

## 2. Alcance confirmado

El módulo debe cubrir el ciclo de vida de activos fijos y consumibles de instalación:

- Registro y catálogo de activos.
- Alta manual y alta asistida de equipos.
- Alta y traslado de computadores por escaneo del usuario, con código de inventario posterior (P-17).
- Ficha técnica de equipos de cómputo y tablets.
- Captura automática mediante endpoint Django y agente local Windows/WMI-CIM.
- Actualización por upgrades con historial.
- Bodega central y bodega de descontinuados.
- Asignación, desasignación, devolución y reasignación.
- Consulta "Mis activos" para el usuario final.
- Roles, permisos y costo confidencial.
- Auditoría, trazabilidad y reportes.
- Uniformes como unidades individuales serializadas, asignadas a empleados.
- Vehículos por placa/VIN, documentos, kilometraje, asignación y estado.
- Consumibles de instalación por proveedor, recepción, consumo, devolución y saldo.
- Requisitos no funcionales RNF-01 a RNF-06.

**No se recorta ninguno de los 16 requerimientos funcionales ni de los 6 no funcionales.** Todos los RF son prioridad Alta y condición de aceptación.

## 3. Límites y exclusiones

Quedan fuera del módulo, salvo decisión contraria del cliente:

- Depreciación contable y asientos financieros.
- Compras, órdenes de compra y cuentas por pagar de activos.
- Nómina y cálculo de pagos.
- App móvil nativa; la vista "Mis activos" será web responsive.
- Empaquetado, instalación y actualización automática del agente local; el backend expone el endpoint autenticado.
- Inventario inicial masivo sin depuración previa; la carga inicial se hará con plantilla y validación. P-17 permite además levantar los computadores desde cero con el escaneo de cada usuario.
- Jerarquía de localizaciones y permisos por localizaciones hijas.

## 4. Puntos de integración con el sistema actual

| Integración | Ubicación | Uso |
|---|---|---|
| `Employee` | `app/workOrder/models.py:53` | Empleado, usuario, rol, estado, fecha de baja, localización principal y nuevo flag de costo |
| `Locations` | `app/workOrder/models.py:42` | Localización del empleado y localización de la asignación; sin jerarquía |
| `employeeLocation` | `app/workOrder/models.py:79` | Localizaciones adicionales del empleado; opción para la asignación |
| `workOrder` | `app/workOrder/models.py:91` | Proyecto u orden de trabajo para consumo de materiales |
| `subcontractor` | `app/workOrder/models.py:516` | Referencia opcional dentro del nuevo modelo `Provider`; no se usa como FK directa de consumibles |
| `vendor` | `app/workOrder/models.py:502` | Referencia opcional dentro del nuevo modelo `Provider`; no se usa como FK directa de consumibles |
| Layout administrativo | `app/templates/index.html` | Base visual, navbar, sidebar y scripts |
| Sidebar | `app/templates/partials/sidebar.html` | Nuevo menú "Asset Inventory" con permisos por rol |
| Configuración | `app/app/settings.py:42` | Registro de la nueva app `assets` |
| URL raíz | `app/app/urls.py` | Inclusión de `assets.urls` |
| Reportes | `reportlab`, `xhtml2pdf`, `xlwt` | PDF y hojas de cálculo, reutilizando dependencias existentes |

## 5. Decisiones técnicas

| ID | Decisión | Estado |
|---|---|---|
| D-01 | Crear una app Django independiente llamada `assets`, registrada en `INSTALLED_APPS`. | Cerrada |
| D-02 | Mantener `DEFAULT_AUTO_FIELD = BigAutoField`; usar PKs automáticos en las nuevas tablas. | Cerrada |
| D-03 | Usar un modelo base `Asset` para activos serializados y `VehicleDetail`, `ComputerAssetDetail` y `UniformDetail` como fichas especializadas. | Cerrada |
| D-04 | Modelar uniformes como unidades individuales serializadas (`Asset` + `UniformDetail`), asignadas a empleados. No se usa stock por cantidad. | Cerrada por P-03 |
| D-05 | El número de inventario físico es único global cuando la categoría lo exige y no se reutiliza. Un superadmin decide en configuración si se genera solo (prefijo y largo del consecutivo) o se digita a mano. Un equipo dado de alta por escaneo queda pendiente de código hasta que un admin, o un manager de su localización, se lo asigna. Los uniformes usan código individual propio y no exigen `inventory_number` por defecto. | Cerrada; modificada por P-17 |
| D-06 | El serial es único cuando se informa; el código de uniforme es único; placa y VIN son únicos para vehículos. | Cerrada |
| D-07 | Un activo solo puede tener una asignación activa; se refuerza con constraint condicional y transacción. | Cerrada |
| D-08 | El costo se protege con un flag explícito adicional en `Employee` (`is_asset_cost_manager`), asignable por los usuarios que administran roles. No se concede automáticamente. | Cerrada por P-02 |
| D-09 | No se agrega jerarquía `parent` a `Locations`. El manager opera sobre su localización exacta, sin descendientes. Las bodegas son independientes de `Locations` y se relacionan con activos/movimientos. | Cerrada por P-01 |
| D-10 | Se crea un modelo nuevo `Provider` con asociación opcional a `vendor` y/o `subcontractor`. El proveedor se registra por lote/movimiento de consumible; un mismo producto puede tener varios proveedores. | Cerrada por P-04 |
| D-11 | El endpoint de captura automática será una vista Django JSON autenticada, sin agregar DRF. El agente local es externo y consume el contrato definido. | Cerrada por P-06 |
| D-12 | La auditoría se escribe explícitamente desde los servicios, no solo con señales de modelo. | Cerrada |
| D-13 | No se eliminan activos físicamente: se usan estados y `is_active`; la auditoría es inmutable. | Cerrada |
| D-14 | Las vistas no consultan modelos directamente para reglas de negocio; usan `services.py` y `selectors.py`. | Cerrada |
| D-15 | Los reportes y exportaciones se generan en una capa de servicios y respetan la misma máscara de costo. | Cerrada |
| D-16 | La navegación y el diseño reutilizan Bootstrap 5/MDB, DataTables y el layout existente. | Cerrada |
| D-17 | La baja de empleado usa `is_active=False` y el `termination_date` existente. En reportes se castea de forma segura a fecha; no se ejecuta data migration. | Cerrada por P-13 |
| D-18 | El token del agente se emite por usuario y dispositivo, se guarda hasheado y es revocable. Cada captura se audita con usuario, dispositivo, IP y fecha. | Cerrada por P-06 |
| D-19 | El escaneo del usuario puede crear un computador y asignárselo, o trasladarle un equipo asignado a otro usuario. Usa un ticket de un solo uso ligado al usuario y el servidor decide según el serial. El traslado es inmediato, con aviso por correo al responsable anterior y disputa que resuelve un admin. Con una disputa abierta, el equipo no se traslada por escaneo; si cambió de manos por otra vía, la disputa se cierra (`closed`) (2026-12-23). | Cerrada por P-17 |
| D-20 | La configuración del código de inventario vive en un modelo de base de datos editable por un superadmin, no en una variable de entorno, para que el cliente la cambie sin pedírselo a TI. | Cerrada por P-17 |

## 6. Supuestos

- El cliente mantiene actualizados empleados, localizaciones y fechas de baja.
- TI autoriza la instalación del agente local en equipos Windows 10/11.
- El usuario autorizado digita o genera el número de inventario físico según la configuración, y responde por su unicidad.
- Todo empleado con computador tiene usuario en el sistema (P-17).
- La bodega central y la bodega de descontinuados se definen antes de la carga inicial.
- El cliente entrega el listado de uniformes y vehículos a controlar.
- Los proveedores de materiales se cargan en el nuevo modelo `Provider` antes de la recepción inicial.
- La información de costo es confidencial y solo se comparte con perfiles autorizados.
- El idioma de la interfaz será inglés, consistente con el panel actual.
- Los reportes de pendientes aceptan que `termination_date` pueda estar vacío o inválido; en ese caso se muestran como "sin fecha válida" y se prioriza `is_active=False`.

## 7. Riesgos detectados

| Riesgo | Impacto | Mitigación |
|---|---|---|
| `Locations` no tiene jerarquía padre/hijo | Manager no puede ver localidades hijas | Aceptado por P-01: alcance por localización exacta, sin hijos |
| Roles actuales son booleanos en `Employee` | Permisos de costo dispersos o inconsistentes | Agregar `is_asset_cost_manager`, helpers centralizados y asignación desde administración de roles |
| `termination_date` es texto, no fecha | Difícil ordenar y filtrar bajas | Parseo seguro en reportes; usar `is_active=False`; sin migración ni cambio de esquema |
| Agente local fuera del repositorio | Retraso en RF-05 | Contrato de endpoint, token y payload cerrado en F0; agente externo coordinado |
| Librerías PDF/Excel antiguas | Exportaciones frágiles | Pruebas tempranas en F4 y fallback a CSV |
| Datos iniciales inconsistentes | Duplicados o fichas incompletas | Plantilla de carga, validaciones y conciliación antes de producción |
| Uniformes serializados aumentan el volumen de activos | Más registros y carga operativa | Código individual, filtros por talla/lote, importación validada y asignación por empleado |
| Un solo desarrollador | Cuello de botella y bus factor | Documentación F0/F1, pruebas automatizadas y avance secuencial por bloques DB |
| Sin HTTPS (P-17) | Un ticket interceptado permitiría dar de alta un equipo o pedir un traslado | Ticket de un solo uso, vence en 30 minutos y cada decisión queda auditada |
| Traslados indebidos entre usuarios (P-17) | Un usuario se queda con el equipo de otro | Correo al responsable anterior, disputa y reversión por un admin |
| Reactivar equipos retirados o descontinuados por escaneo (P-17) | Vuelve a uso un equipo dado de baja | Aviso a los admins y auditoría |

## 8. Criterios de salida de F0

F0 se considera cerrada cuando:

- [x] El cliente confirma las decisiones P-01, P-02, P-03, P-04, P-06 y P-13.
- [x] Está actualizado el modelo de datos y el diccionario de campos con esas decisiones.
- [x] Están actualizadas las reglas de asignación, descontinuación y devolución.
- [x] Está actualizada la matriz de permisos y la regla de costo.
- [x] Está definido el contrato del agente local y el token por dispositivo.
- [x] Está actualizado el backlog RF/AC y el plan de pruebas.
- [x] No existen preguntas bloqueantes para iniciar F1.
- [ ] Firma formal del acta de cierre F0.
