# F0 · Modelo de datos y diccionario

**App:** `assets`  
**Base de datos:** PostgreSQL  
**Estado:** Actualizada con decisiones P-01, P-02, P-03, P-04, P-06, P-13, P-15, P-17 y P-18  
**Relacionado:** `01-alcance-y-decisiones.md`

## 1. Convenciones

- PK automática `BigAutoField` en todas las tablas nuevas.
- Fechas de auditoría: `created_at`, `updated_at`; usuario: `created_by`, `updated_by` como FK a `auth.User` con `SET_NULL`.
- Costos y cantidades con `DecimalField`, nunca `FloatField`.
- No se eliminan activos ni historiales: se usan estados, `is_active` y auditoría inmutable.
- Los borrados de catálogos usan `PROTECT` cuando afectan historial.
- Nombres de tablas generados por Django; no se fuerzan nombres manuales salvo decisión posterior.
- Los campos de costo solo se incluyen en selectores autorizados.
- No se modifica `Locations` para agregar jerarquía.
- La localización de una asignación se guarda como dato histórico; no se hereda por jerarquía.

## 2. Diagrama entidad-relación conceptual

```text
Employee 1---N AssetAssignment N---1 Asset
Employee N---1 Locations (localización principal)
Locations 1---N AssetAssignment (localización exacta de la asignación; opcional por P-17)
Employee N---N Locations (employeeLocation; opciones adicionales)

AssetCategory 1---N Asset
Warehouse 1---N Asset (bodega actual)
Warehouse 1---N Warehouse (parent/children; subbodegas)
Warehouse 1---N WarehouseMovement
Asset 1---1 ComputerAssetDetail
Asset 1---N ComputerSoftware (P-18)
Asset 1---N AssetTransfer (P-17; de una asignación a otra)
Asset 1---1 VehicleDetail
Asset 1---1 UniformDetail
Asset 1---N AssetPhoto
Asset 1---N AssetVersion
Asset 1---N WarehouseMovement
Asset 1---N AssetAuditLog

Provider N---1 vendor (opcional)
Provider N---1 subcontractor (opcional)
Provider 1---N ConsumableLot
Provider 1---N ConsumableMovement
ConsumableMaterial 1---N ConsumableLot N---1 Warehouse
ConsumableLot 1---N ConsumableMovement
ConsumableMovement N---1 workOrder (proyecto, opcional)

CaptureDevice N---1 User
Employee 1---1 User
```

**Notas estructurales:**

- No existe `Locations.parent`.
- `Warehouse` es independiente de `Locations`; puede tener `parent` solo para subbodegas.
- No existen `UniformItem`, `UniformDelivery` ni `UniformMovement` por cantidad.
- Los uniformes son `Asset` con `UniformDetail` y se asignan con `AssetAssignment`.
- Los consumibles usan `Provider`; no usan FK directa a `subcontractor` ni a `vendor`.
- `Asset` no guarda `current_location`; la localización se obtiene de la asignación activa o del reporte.

## 3. Catálogos y bodegas

### 3.1 `AssetCategory`

Categorías configurables de activos.

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | BigAutoField | PK |
| `code` | CharField(50) | Único, obligatorio |
| `name` | CharField(150) | Obligatorio |
| `kind` | CharField(20), choices | `computer`, `tablet`, `peripheral`, `furniture`, `uniform`, `vehicle`, `other` |
| `description` | TextField | Opcional |
| `requires_serial` | BooleanField | Default `True` para serializados |
| `requires_inventory_number` | BooleanField | Default `True` para serializados; `False` por defecto para uniformes |
| `requires_technical_sheet` | BooleanField | Default `True` para computador/tablet |
| `is_active` | BooleanField | Default `True` |
| `created_at`, `updated_at` | DateTimeField | Auditoría |

**Reglas:**

- No se elimina una categoría con activos asociados.
- Inactivar una categoría no altera activos existentes.
- El `kind` define qué ficha y formulario se muestra.
- Para `kind='uniform'`, la prenda usa `UniformDetail.uniform_code` como identificador individual y no exige `inventory_number`.

### 3.2 `Warehouse`

Bodegas y subbodegas. Es un modelo independiente de `Locations`.

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | BigAutoField | PK |
| `code` | CharField(50) | Único, obligatorio |
| `name` | CharField(150) | Obligatorio |
| `warehouse_type` | CharField(20), choices | `central`, `secondary`, `discontinued` |
| `parent` | FK self | Opcional; permite subbodegas, incluida la de descontinuados |
| `is_central` | BooleanField | Solo una bodega central activa |
| `address` | CharField(250) | Opcional; texto libre, no FK a `Locations` |
| `is_active` | BooleanField | Default `True` |
| `created_at`, `updated_at` | DateTimeField | Auditoría |

**Restricciones:**

- `UniqueConstraint` condicional para una sola bodega central activa.
- La bodega de descontinuados debe existir antes de operar RF-08.
- Un activo siempre debe tener bodega actual válida.
- No se relaciona con `Locations`; la localización es un dato de asignación/reporte.

## 4. Activos serializados

### 4.1 `Asset`

Activo fijo controlado por unidad.

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | BigAutoField | PK |
| `category` | FK `AssetCategory` | `PROTECT`, obligatorio |
| `name` | CharField(200) | Obligatorio |
| `description` | TextField | Opcional |
| `brand` | CharField(120) | Opcional |
| `model` | CharField(120) | Opcional |
| `serial_number` | CharField(120) | Único cuando no está vacío |
| `inventory_number` | CharField(80) | Único cuando no está vacío; manual; obligatoriedad según categoría |
| `status` | CharField(20), choices | `available`, `assigned`, `discontinued`, `retired`, `maintenance` |
| `needs_review` | BooleanField | Default `False`; `True` en borradores creados por el agente de captura hasta que tengan número de inventario |
| `scan_alert` | CharField(20), choices | P-17. Vacío por defecto; `retired`, `discontinued`, `maintenance` o `inactive` cuando el escaneo asigna un equipo en ese estado. Lo limpia un admin con "Mark reviewed" (auditoría `review_scan_alert`) |
| `current_warehouse` | FK `Warehouse` | `PROTECT`, obligatorio |
| `is_active` | BooleanField | Default `True` |
| `acquisition_cost` | DecimalField(12,2) | Restringido, opcional |
| `purchase_date` | DateField | Restringido, opcional |
| `supplier` | CharField(200) | Restringido, opcional; texto informativo |
| `replacement_cost` | DecimalField(12,2) | Restringido, opcional |
| `cost_updated_at` | DateTimeField | Opcional |
| `cost_updated_by` | FK `User` | Opcional |
| `created_at`, `updated_at` | DateTimeField | Auditoría |
| `created_by`, `updated_by` | FK `User` | Auditoría |

**Restricciones:**

- `UniqueConstraint` condicional en `serial_number`.
- `UniqueConstraint` condicional en `inventory_number`.
- `CheckConstraint` de costos >= 0.
- Un activo `available` debe tener bodega; no puede asignarse si no está disponible.
- Un activo `discontinued` o `retired` no puede asignarse.
- El número de inventario no se reutiliza al pasar a baja.
- No existe `current_location`; la localización se toma de `AssetAssignment.location`.

**Índices:**

- `category`, `status`, `current_warehouse`, `inventory_number`, `serial_number`.
- Compuesto `status + current_warehouse`.
- `brand`, `model` para filtros de RF-07.

### 4.2 `AssetPhoto`

Fotografías opcionales del activo.

| Campo | Tipo | Reglas |
|---|---|---|
| `asset` | FK `Asset` | `CASCADE`, obligatorio |
| `image` | ImageField | `upload_to='assets/photos/'` |
| `caption` | CharField(200) | Opcional |
| `is_primary` | BooleanField | Default `False` |
| `created_at` | DateTimeField | Auditoría |
| `created_by` | FK `User` | Auditoría |

**Restricción:** una sola foto primaria por activo, validada en servicio.

### 4.3 `ComputerAssetDetail`

Ficha técnica de equipo de cómputo o tablet. Es la tabla destino del endpoint de captura.

| Campo | Tipo | Reglas |
|---|---|---|
| `asset` | OneToOne `Asset` | `CASCADE` |
| `os_name` | CharField(100) | Opcional |
| `os_version` | CharField(100) | Opcional |
| `architecture` | CharField(50) | Opcional |
| `hostname` | CharField(150) | Opcional |
| `processor` | CharField(200) | Opcional |
| `cores` | PositiveIntegerField | Opcional |
| `threads` | PositiveIntegerField | Opcional |
| `ram_total_mb` | PositiveIntegerField | Opcional |
| `disks` | JSONField | Lista de discos reportados por el agente |
| `gpu` | CharField(200) | Opcional |
| `mac_addresses` | JSONField | Lista de direcciones MAC reportadas |
| `device_type` | CharField(20), choices | Opcional; chasis que reporta Windows: `laptop`, `desktop`, `all_in_one`, `tablet`, `mini_pc`, `other` (P-17) |
| `peripherals` | JSONField | Lista de monitores y periféricos conectados; no se crean como activos (P-17) |
| `detected_serial_number` | CharField(120) | Opcional; valor capturado para comparar con `Asset.serial_number` |
| `agent_version` | CharField(50) | Opcional |
| `capture_source` | CharField(20), choices | `manual`, `agent`, `import`, `self_scan` (P-15) |
| `captured_at` | DateTimeField | Opcional; fecha reportada por el agente |
| `received_at` | DateTimeField | Opcional; fecha de recepción en el servidor |
| `raw_payload` | JSONField | Payload original del agente, sin la lista `software` (P-18) |
| `updated_at` | DateTimeField | Auditoría |
| `updated_by` | FK `User` | Auditoría |

**Regla:** todos los campos técnicos son opcionales; la ficha se crea aunque falten datos (RF-04/AC-04.2).

### 4.4 `VehicleDetail`

Ficha específica de vehículo.

| Campo | Tipo | Reglas |
|---|---|---|
| `asset` | OneToOne `Asset` | `CASCADE` |
| `license_plate` | CharField(20) | Único, obligatorio |
| `vin` | CharField(50) | Único, obligatorio |
| `year` | PositiveSmallIntegerField | Opcional |
| `color` | CharField(50) | Opcional |
| `vehicle_type` | CharField(80) | Opcional |
| `mileage` | PositiveIntegerField | Default `0` |
| `soat_number` | CharField(80) | Opcional |
| `soat_expiry` | DateField | Opcional |
| `technomechanical_number` | CharField(80) | Opcional |
| `technomechanical_expiry` | DateField | Opcional |
| `insurance_number` | CharField(80) | Opcional |
| `insurance_expiry` | DateField | Opcional |
| `updated_at` | DateTimeField | Auditoría |
| `updated_by` | FK `User` | Auditoría |

**Índices:** `license_plate`, `vin`, fechas de vencimiento.

**Pendiente P-05:** si se requieren archivos adjuntos de documentos, se agrega un modelo de documentos; por ahora se guardan metadatos y vencimientos.

### 4.5 `UniformDetail`

Ficha de una prenda individual serializada. Cada fila representa una unidad física asignable.

| Campo | Tipo | Reglas |
|---|---|---|
| `asset` | OneToOne `Asset` | `CASCADE`; el activo debe ser de categoría `uniform` |
| `uniform_code` | CharField(80) | Único, obligatorio; identificador individual de la prenda |
| `garment_type` | CharField(120) | Obligatorio |
| `size` | CharField(30) | Obligatorio |
| `color` | CharField(50) | Opcional |
| `lot_code` | CharField(80) | Obligatorio; trazabilidad de lote |
| `replaces_uniform` | FK self | Opcional; enlace al uniforme reemplazado |
| `notes` | TextField | Opcional |
| `created_at`, `updated_at` | DateTimeField | Auditoría |

**Reglas:**

- No existe stock por cantidad; cada prenda es un `Asset`.
- La entrega, devolución y reasignación usan `AssetAssignment`.
- La reposición se registra cerrando la asignación anterior, creando/asignando la nueva prenda y auditando la acción `replacement`.
- `Asset.inventory_number` no es obligatorio para uniformes por defecto.
- No se puede asignar una prenda `discontinued` o `retired`.

### 4.6 `AssetVersion`

Historial de versiones de ficha técnica y auditoría de upgrades.

| Campo | Tipo | Reglas |
|---|---|---|
| `asset` | FK `Asset` | `CASCADE`, obligatorio |
| `version_number` | PositiveIntegerField | Consecutivo por activo |
| `snapshot` | JSONField | Copia de la ficha al momento |
| `changed_fields` | JSONField | Campos modificados. En capturas con software, la clave `software` guarda solo un resumen (P-18, ver 4.7) |
| `source` | CharField(20), choices | `manual`, `agent`, `upgrade`, `import`, `self_scan` (P-15) |
| `created_at` | DateTimeField | Auditoría |
| `created_by` | FK `User` | Auditoría |

**Restricción:** `UniqueConstraint(asset, version_number)`.

### 4.7 `ComputerSoftware` (P-18)

Software instalado en un computador o tablet, tal como lo reportó la última captura.

| Campo | Tipo | Reglas |
|---|---|---|
| `asset` | FK `Asset` | `CASCADE`, obligatorio; `related_name='software_items'` |
| `name` | CharField(255) | Obligatorio |
| `version` | CharField(100) | Opcional |
| `publisher` | CharField(255) | Opcional |
| `install_date` | DateField | Opcional; el agente la envía como `AAAAMMDD` o `AAAA-MM-DD` |
| `capture_source` | CharField(20), choices | Mismas opciones que `ComputerAssetDetail.capture_source`; en la práctica `agent` o `self_scan` |
| `captured_at` | DateTimeField | Fecha reportada por la captura |

**Orden:** `name`, `version`, `id`. **Índices:** `(asset, name)` y `name`.

**Reglas:**

- Se usa un modelo propio y no un campo JSON, para poder buscar y reportar por programa.
- Cada captura que trae `software` reemplaza la lista completa del equipo; una lista vacía la deja vacía. Si la captura no trae el campo, o la lectura falló en el equipo (`null`), se conserva la lista anterior.
- `AssetVersion.changed_fields.software` y `AssetAuditLog.after.software` guardan solo un resumen: `count`, `added_count`, `removed_count` y hasta 50 nombres agregados y quitados (`added`, `removed`). `before.software_count` guarda el total anterior.
- Los nombres de programas del historial se ocultan al mostrarlos a quien no puede ver el software (03 · RF-04, P-18); lo guardado no cambia.

## 5. Asignaciones y movimientos

### 5.1 `AssetAssignment`

Asignación formal de un activo o uniforme a un empleado.

| Campo | Tipo | Reglas |
|---|---|---|
| `asset` | FK `Asset` | `PROTECT`, obligatorio |
| `employee` | FK `Employee` | `PROTECT`, obligatorio |
| `location` | FK `Locations` | `PROTECT`, opcional; localización exacta de la asignación. Vacía significa "pendiente de ubicación" y solo la crea el escaneo de P-17 cuando el empleado no tiene `Employee.Location` |
| `assigned_at` | DateTimeField | Obligatorio |
| `assigned_by` | FK `User` | `SET_NULL` |
| `observations` | TextField | Opcional |
| `returned_at` | DateTimeField | Opcional; null = activa |
| `returned_by` | FK `User` | Opcional |
| `return_reason` | CharField(250) | Opcional |
| `final_status` | CharField(20) | Opcional |

**Restricciones:**

- `UniqueConstraint(asset, condition=returned_at is null)` para una sola asignación activa.
- No se asigna a empleado inactivo.
- No se asigna activo no disponible.
- La localización por defecto es `Employee.Location`; se puede elegir una adicional de `employeeLocation`.
- La localización se guarda en la asignación para reportes y alcance del manager.
- No se aplica herencia por localizaciones hijas.
- Como `location` es opcional, `select_for_update()` sobre asignaciones con `select_related('location')` debe usar `of=('self',)`: PostgreSQL no bloquea el lado opcional de un LEFT JOIN.

### 5.2 `WarehouseMovement`

Movimientos de bodega del activo.

| Campo | Tipo | Reglas |
|---|---|---|
| `asset` | FK `Asset` | `PROTECT` |
| `from_warehouse` | FK `Warehouse` | Opcional |
| `to_warehouse` | FK `Warehouse` | Opcional |
| `movement_type` | CharField(30), choices | `entry`, `exit`, `transfer`, `discontinuation`, `retirement`, `return` |
| `reason` | CharField(250) | Obligatorio |
| `notes` | TextField | Opcional |
| `created_at` | DateTimeField | Auditoría |
| `created_by` | FK `User` | Auditoría |

**Regla:** todo cambio de bodega genera movimiento y registro de auditoría.

### 5.3 Ciclo de vida del uniforme

```text
Recepción de prenda -> Asset + UniformDetail disponible en bodega
Asignación -> AssetAssignment(asset=uniforme, employee, location)
Devolución -> cierra AssetAssignment y devuelve a bodega
Reposición -> cierra asignación anterior, asigna nueva prenda, audit action=replacement
Baja -> Asset.status=discontinued/retired; conserva historial
```

No se descuenta stock; se cambia el estado y la asignación de la unidad.

## 6. Consumibles de instalación

### 6.1 `Provider`

Proveedor de materiales. Puede estar asociado opcionalmente a un `vendor` y/o `subcontractor` existente.

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | BigAutoField | PK |
| `code` | CharField(50) | Único, obligatorio |
| `name` | CharField(200) | Obligatorio |
| `tax_id` | CharField(50) | Opcional |
| `vendor` | FK `vendor` | Opcional; `SET_NULL` |
| `subcontractor` | FK `subcontractor` | Opcional; `SET_NULL` |
| `contact_name` | CharField(150) | Opcional |
| `phone` | CharField(50) | Opcional |
| `email` | EmailField | Opcional |
| `is_active` | BooleanField | Default `True` |
| `created_at`, `updated_at` | DateTimeField | Auditoría |

**Reglas:**

- Un mismo material puede recibirse de distintos proveedores.
- El proveedor se registra por lote y por movimiento.
- No se usa `subcontractor` ni `vendor` como FK directa de consumibles.

### 6.2 `ConsumableMaterial`

Material fungible de instalación.

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | BigAutoField | PK |
| `code` | CharField(60) | Único |
| `name` | CharField(200) | Obligatorio |
| `description` | TextField | Opcional |
| `unit_of_measure` | CharField(30) | Obligatorio |
| `ownership` | CharField(20), choices | `company`, `third_party` |
| `minimum_stock` | DecimalField(12,2) | >= 0 |
| `is_active` | BooleanField | Default `True` |
| `created_at`, `updated_at` | DateTimeField | Auditoría |

**Regla:** solo se controla stock de materiales de instalación; no se trata como activo serializado.

### 6.3 `ConsumableLot`

Lote recibido de un material, desde un proveedor concreto.

| Campo | Tipo | Reglas |
|---|---|---|
| `material` | FK `ConsumableMaterial` | `PROTECT` |
| `lot_code` | CharField(80) | Obligatorio |
| `warehouse` | FK `Warehouse` | `PROTECT` |
| `provider` | FK `Provider` | Obligatorio; `PROTECT` |
| `project` | FK `workOrder` | Opcional |
| `quantity_received` | DecimalField(12,2) | >= 0 |
| `quantity_on_hand` | DecimalField(12,2) | >= 0 |
| `unit_cost` | DecimalField(12,2) | Restringido |
| `received_date` | DateField | Obligatorio |
| `is_active` | BooleanField | Default `True` |
| `created_at`, `updated_at` | DateTimeField | Auditoría |

**Restricción:** único por `material + lot_code + warehouse + provider`.

### 6.4 `ConsumableMovement`

Recepción, consumo, devolución y ajuste.

| Campo | Tipo | Reglas |
|---|---|---|
| `material` | FK `ConsumableMaterial` | `PROTECT` |
| `lot` | FK `ConsumableLot` | `PROTECT` |
| `movement_type` | CharField(20), choices | `receipt`, `consumption`, `return`, `adjustment` |
| `quantity` | DecimalField(12,2) | > 0 |
| `movement_date` | DateField | Obligatorio |
| `employee` | FK `Employee` | Opcional; responsable |
| `project` | FK `workOrder` | Opcional |
| `provider` | FK `Provider` | Opcional; se hereda del lote si no se informa |
| `notes` | TextField | Opcional |
| `created_at` | DateTimeField | Auditoría |
| `created_by` | FK `User` | Auditoría |

**Regla:** el saldo se actualiza con transacción y bloqueo; no se permite cantidad negativa.

## 7. Captura automática

### 7.1 `CaptureDevice`

Token revocable por usuario y dispositivo para el agente externo.

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | BigAutoField | PK |
| `user` | FK `User` | `PROTECT`, obligatorio |
| `device_name` | CharField(150) | Obligatorio |
| `device_identifier` | CharField(150) | Único, obligatorio |
| `token_hash` | CharField(128) | Único, obligatorio; nunca se guarda el token plano |
| `is_active` | BooleanField | Default `True` |
| `last_seen_at` | DateTimeField | Opcional |
| `revoked_at` | DateTimeField | Opcional |
| `expires_at` | DateTimeField | Opcional; vencimiento del token (7, 30 o 90 días al emitir; nulo = sin vencimiento). Los dispositivos emitidos antes de la migración `0007` quedan sin vencimiento |
| `created_at` | DateTimeField | Auditoría |
| `created_by` | FK `User` | Auditoría |

**Regla:** un token revocado o inactivo no puede capturar ni actualizar activos.

### 7.2 Contrato de captura

- Endpoint: `POST /assets/api/capture/`.
- Autenticación: `Authorization: Bearer <token>`; el token se valida contra `CaptureDevice.token_hash`; un token vencido (`expires_at` pasado) responde 401 igual que uno revocado.
- Payload: `asset_id` opcional, `hostname`, `os_name`, `os_version`, `architecture`, `processor`, `cores`, `threads`, `ram_total_mb`, `disks[]`, `gpu`, `mac_addresses[]`, `serial_number`, `brand`, `model`, `captured_at`, `agent_version` y `software[]` (P-18).
- `brand` y `model` (desde `it-capture-1.2`, `self-scan-1.2` y `register-scan-1.1`): fabricante y modelo de `Win32_ComputerSystem`; en Lenovo el modelo sale de `Win32_ComputerSystemProduct.Version` (p. ej. "ThinkPad T14"). Texto de hasta 120 caracteres. Un valor genérico (`To be filled by O.E.M.`, `System manufacturer`, `System Product Name`, `Default string`, etc.) se descarta. Van a `Asset.brand` y `Asset.model` y solo llenan los que están vacíos: nunca reemplazan lo que ya tiene el activo. Lo que se llena queda en la auditoría (`before`/`after`) y en `AssetVersion.changed_fields['asset']`, y aparece en `updated_fields`. Aplica igual al agente, al autoescaneo y al alta por escaneo; el equipo nuevo de P-17 se crea con ellos.
- `software[]` (P-18): lista de objetos `name`, `version`, `publisher` e `install_date`. Más de 1500 programas rechaza la captura. Los textos largos se recortan al largo del campo en vez de rechazarla; se descartan las entradas sin nombre o que no son objeto, y los duplicados de nombre y versión sin distinguir mayúsculas. Una fecha con otro formato queda vacía. Reemplaza la lista según 4.7.
- No se acepta `inventory_number` ni campos de costo desde el agente.
- Si `asset_id` existe, actualiza ese activo.
- Si no hay `asset_id` pero el `serial_number` coincide con un activo existente, actualiza ese activo.
- Sin `asset_id`, un serial vacío o genérico (`To be filled by O.E.M.`, `Default string`, etc.) no identifica al equipo: la captura se rechaza con `This computer reports no usable serial number (<serial>). Send the asset_id of the asset to update.`, no busca ni crea activos y queda auditada como `denied`. La búsqueda por serial no distingue mayúsculas ni espacios al inicio o al final.
- Con `asset_id`, si el activo ya tiene un serial real (no vacío ni genérico), el serial detectado debe coincidir (sin distinguir mayúsculas ni espacios). Si no coincide, la captura se rechaza con el código `serial_mismatch` y el mensaje `This computer's serial number (<detectado>) does not match asset #<id> (<registrado>). Check the asset ID.`; nada se modifica y queda auditada como `denied`. Si el activo no tiene serial real y el equipo reporta uno real, ese serial se registra en el activo, salvo que ya pertenezca a otro activo: en ese caso se rechaza con `serial_in_use` (`The serial number <serial> is already registered for asset #<id>. Check the asset ID.`).
- Los campos técnicos que llegan vacíos no borran el valor que ya tenía la ficha, igual que en el autoescaneo.
- Si no hay coincidencia, crea un activo borrador en la categoría y bodega por defecto configuradas, sin número de inventario. Queda marcado con `needs_review=True` ("Pending review") hasta que un administrador le registre número de inventario; mientras tanto no se puede asignar (`Complete the inventory number before assigning this asset.`). Editarlo sin número de inventario no quita la marca.
- Respuesta: `asset_id`, `created`, `updated_fields`, `missing_fields`, `errors`.
- Toda captura se audita con usuario, dispositivo, IP, fecha y `agent_version`.

### 7.3 `CaptureTicket` (P-15, P-17)

Ticket de un solo uso para que el usuario escanee un equipo que tiene asignado (`self_scan`) o dé de alta o se traslade un computador (`register`, P-17).

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | BigAutoField | PK |
| `user` | FK `User` | `PROTECT`, obligatorio; quien pidió el ticket |
| `purpose` | CharField(20), choices | `self_scan` (por defecto) o `register` (P-17) |
| `asset` | FK `Asset` | `PROTECT`; obligatorio en `self_scan`, solo `computer`/`tablet`. En `register` queda vacío al emitir y guarda el equipo encontrado si espera confirmación |
| `assignment` | FK `AssetAssignment` | `PROTECT`; obligatorio en `self_scan`: asignación activa del empleado del usuario al emitir. Vacío en `register` |
| `pending_payload` | JSONField | Captura guardada mientras el traslado espera confirmación (P-17); se aplica al confirmar y se descarta si vence el ticket |
| `token_hash` | CharField(128) | Único, obligatorio; nunca se guarda el ticket plano |
| `expires_at` | DateTimeField | Obligatorio; emisión + 30 minutos |
| `used_at` | DateTimeField | Opcional; se marca en cualquier intento de captura |
| `result` | CharField(30), choices | `pending`, `captured`, `rejected`, `expired`, `cancelled`, `awaiting_confirmation` (P-17); `superseded` queda solo para tickets históricos |
| `result_code` | CharField(40) | Opcional; motivo del rechazo, p. ej. `serial_mismatch`, `serial_generic`, `serial_missing`, `assignment_inactive` |
| `result_detail` | CharField(300) | Opcional; mensaje mostrado al usuario (P-16) o lista de campos actualizados |
| `created_at` | DateTimeField | Auditoría |
| `created_ip` | GenericIPAddressField | Opcional |

**Reglas:** un ticket con `used_at`, vencido o con `result` distinto de `pending` no puede capturar. Solo un ticket pendiente vigente por usuario y activo: emitir otro se rechaza con `scan_in_progress` hasta que el usuario lo cancele (`cancelled`) o venza (`expired`). Máximo 10 tickets por usuario por hora. Un ticket `awaiting_confirmation` solo se confirma antes de `expires_at` (P-17). **Restricción:** `CheckConstraint` que exige `asset` y `assignment` cuando `purpose = self_scan`. **Índices:** `token_hash`, `(user, created_at)`.

### 7.4 Contrato de autoescaneo (P-15)

- Endpoint: `POST /assets/api/self-scan/`, exento de CSRF y autenticado solo por el ticket.
- Autenticación: `Authorization: Bearer <ticket>`, validado contra `CaptureTicket.token_hash`.
- Payload: los mismos campos técnicos del contrato 7.2. `asset_id` es opcional y, si viene, debe coincidir con el del ticket.
- No acepta `inventory_number`, campos de costo ni campos inesperados.
- Revalida al capturar: ticket vigente y sin usar, usuario y empleado activos, asignación todavía activa, activo `computer`/`tablet`.
- Serial: si el activo tiene `serial_number`, el detectado debe coincidir (normalizado); los seriales genéricos nunca coinciden. Si el activo no tiene serial registrado, se rechaza con `error_code=serial_missing`. Un serial distinto se rechaza con `error_code=serial_mismatch` y un mensaje con ambos seriales; uno genérico, con `error_code=serial_generic` (P-16).
- Nunca crea activos ni modifica `Asset` (inventario, serial, costo, estado, bodega) ni la asignación.
- Solo actualiza campos de `ComputerAssetDetail` que lleguen con valor; los vacíos no borran.
- El software se reemplaza con las reglas de 4.7 y origen `self_scan`; un escaneo rechazado no lo toca (P-18).
- Respuesta: `asset_id`, `updated_fields`, `missing_fields`, `errors`, `error_code`. Códigos: 200 éxito, 400 payload inválido, 401 ticket inválido/vencido/usado, 403 asignación o serial no válidos, 404 función deshabilitada.
- Estado para la espera de My Assets: `GET /assets/my-assets/scan-status/<ticket_id>/`, con sesión y solo para tickets del propio usuario (404 en otro caso). Devuelve `status` (`pending`, `captured`, `rejected`, `expired`, `cancelled`), `error_code`, `message`, `updated_fields`, `serials` y `hint` (solo en rechazos por serial) y `expires_at`.
- Cancelación: `POST /assets/my-assets/scan-status/<ticket_id>/cancel/`, con sesión y CSRF, solo para un ticket pendiente propio (409 `not_pending` si ya terminó).
- Auditoría: `issue_scan_ticket` al emitir, `self_capture` al capturar y `denied` en cada rechazo, persistida aunque la captura haga rollback.

### 7.4.1 Contrato de alta y traslado por escaneo (P-17)

- Descarga del script: `POST /assets/my-assets/register-scan/`, con sesión y CSRF. Exige `ownership_confirmed` (`1`, `on` o `true`); sin él responde 400 `ownership_not_confirmed` y queda `denied`. Emite un ticket `register` y descarga `register-scan.cmd` con las cabeceras `X-Scan-Ticket-Id`, `X-Scan-Status-Url`, `X-Scan-Cancel-Url` y `X-Scan-Confirm-Url`. Con `Accept: application/json` los errores vuelven en JSON; si no, redirige a My Assets con el mensaje.
- Endpoint: `POST /assets/api/register-scan/`, exento de CSRF y autenticado solo por el ticket `register` (`Authorization: Bearer <ticket>`). Un ticket `self_scan` responde 401 `invalid_ticket`.
- Payload: los campos técnicos de 7.2 sin `asset_id` (si viene, 400 `invalid_payload`), más `is_virtual_machine` (booleano), `device_type` (chasis: `laptop`, `desktop`, `all_in_one`, `tablet`, `mini_pc` u `other`) y `peripherals` (lista de `{kind, name, manufacturer, serial_number}`, máximo 50; `kind` entre `monitor`, `keyboard`, `mouse`, `dock`, `printer`, `webcam`, `headset` u `other`).
- Respuesta: `status` (`registered`, `assigned`, `updated` o `awaiting_confirmation`), `asset_id`, `current_holder` (nombre de A, solo en `awaiting_confirmation`), `alert` (`retired`, `discontinued`, `maintenance` o `inactive`), `updated_fields`, `missing_fields`, `errors` y `error_code`. Los errores usan el formato de 7.4.
- Ticket terminado: `CaptureTicket.result_code` guarda el resultado (`registered`, `assigned`, `updated` o `transferred`); en los rechazos guarda el código del error.
- Estado para la espera de My Assets (P17-4): el mismo `GET /assets/my-assets/scan-status/<ticket_id>/` de 7.4 agrega `purpose`, `outcome` (el resultado, solo en `captured`), `asset_name` y `current_holder`. Con `awaiting_confirmation` no se da por terminado (`finished=false`) y `seconds_left` cuenta hasta el vencimiento del ticket; vencido, pasa a `expired` con el mensaje `The transfer confirmation expired. Scan the computer again.`
- Confirmación: `POST /assets/my-assets/scan-status/<ticket_id>/confirm/`, con sesión y CSRF, solo para tickets `register` propios (404 en otro caso). Llama a `confirm_scan_transfer` y responde el estado del ticket; errores 409 `not_awaiting`, `ticket_expired` o `transfer_changed`, y 403 `asset_limit`. "Decline" usa la cancelación de 7.4 y deja `result_code=transfer_declined`.
- Disputa: `POST /assets/my-assets/transfers/<transfer_id>/dispute/`, con sesión y CSRF y campo `reason` (obligatorio, hasta 500 caracteres, espacios normalizados). Solo la persona que tenía el equipo, dentro de los 7 días y con el traslado `completed`; pasa a `disputed` con `disputed_at`, `disputed_by` y `dispute_reason`, y audita `dispute_transfer` con before/after. Otra persona recibe 404 y queda `denied`; fuera de plazo o ya disputado, mensaje de error y `denied` con `code=dispute_closed`. No cambia la asignación.
- Script `register-scan-1.1` (la `1.0` no enviaba marca ni modelo): repite la advertencia de propiedad; detecta máquina virtual por fabricante, modelo y BIOS y la envía para que el servidor la rechace y la audite; lee el chasis de `Win32_SystemEnclosure`; lee monitores externos (`WmiMonitorID`, sin la pantalla interna), teclados, mouse y cámaras USB o Bluetooth (sin los integrados) e impresoras USB. No detecta docks ni audífonos. Si falla la lectura de periféricos o chasis, el escaneo sigue.

### 7.5 `AssetTransfer` (P-17)

Traslado por escaneo de un equipo asignado a otro usuario (A) hacia quien escanea. Se crea solo al confirmar.

| Campo | Tipo | Reglas |
|---|---|---|
| `asset` | FK `Asset` | `PROTECT`, obligatorio |
| `from_assignment` | FK `AssetAssignment` | `PROTECT`, obligatorio; asignación de A, cerrada en la misma transacción |
| `to_assignment` | FK `AssetAssignment` | `PROTECT`, obligatorio; asignación nueva de quien escanea |
| `ticket` | FK `CaptureTicket` | `SET_NULL`, opcional; ticket `register` que originó el traslado |
| `transferred_at` | DateTimeField | Obligatorio |
| `status` | CharField(20), choices | `completed` (por defecto), `disputed`, `confirmed`, `reverted` |
| `disputed_at`, `disputed_by`, `dispute_reason` | DateTimeField, FK `User`, CharField(500) | Opcionales; los llena la disputa de A |
| `resolved_at`, `resolved_by`, `resolution_note` | DateTimeField, FK `User`, CharField(500) | Opcionales; los llena el admin al confirmar o revertir |

**Reglas:** A puede disputar mientras `status = completed` y no hayan pasado 7 días desde `transferred_at` (`TRANSFER_DISPUTE_DAYS`; el plazo se calcula y no se guarda). Solo un admin (`can_manage_assets`) resuelve, y solo con `status = disputed` (P17-5, `services.resolve_transfer`): `confirm` deja `confirmed`; `revert` cierra la asignación de quien escaneó y crea una nueva para A en la localización de `from_assignment`, sin el tope de 3, y deja `reverted`. Se rechaza, con auditoría `denied`, si el equipo cambió de manos desde el traslado o si A ya no está activo. **Índices:** `status`, `transferred_at`.

### 7.6 `InventoryCodeSettings` (P-17)

Configuración del código de inventario, editable solo por un superadmin (D-20). Es un único registro (`pk = 1`), que `InventoryCodeSettings.load()` crea si no existe.

| Campo | Tipo | Reglas |
|---|---|---|
| `enabled` | BooleanField | Por defecto `False`; habilitado, el sistema genera el código, y apagado se digita a mano |
| `prefix` | CharField(20) | Opcional, p. ej. `WC-` |
| `number_length` | PositiveSmallIntegerField | Por defecto 5; `CheckConstraint` >= 1 |
| `next_number` | PositiveIntegerField | Por defecto 1; `CheckConstraint` >= 1 |
| `updated_at`, `updated_by` | DateTimeField, FK `User` | Auditoría |

**Formato:** `format_code(n)` devuelve el prefijo y el número con ceros a la izquierda hasta `number_length`, p. ej. `WC-00001`. Un número más largo no se recorta.

**Uso (P17-6):** la pantalla `/assets/inventory-code/settings/` (solo `is_superAdmin` sin `is_read_only`) guarda los cuatro campos con `services.update_inventory_code_settings`; `number_length` va de 1 a 12 y el código resultante no pasa de 80 caracteres. `services.assign_inventory_code` bloquea el activo y este registro con `select_for_update`: habilitado, toma `next_number`, salta los códigos que ya usa otro activo y deja `next_number` en el siguiente; apagado, exige el código digitado y único. Solo actúa si el activo no tiene número, quita `needs_review`, crea una `AssetVersion` y audita `assign_inventory_code`. La ubicación pendiente la completa un admin con `services.set_assignment_location` (cualquier localización activa; auditoría `update` sobre `assignment`).

## 8. Auditoría

### 8.1 `AssetAuditLog`

Bitácora explícita de operaciones relevantes.

| Campo | Tipo | Reglas |
|---|---|---|
| `entity_type` | CharField(30), choices | `asset`, `assignment`, `warehouse`, `uniform`, `provider`, `consumable`, `cost`, `capture_device`, `capture_ticket` (P-15), `transfer` e `inventory_code_settings` (P-17) |
| `entity_id` | CharField(64) | ID afectado |
| `action` | CharField(40) | `create`, `update`, `assign`, `unassign`, `return`, `replacement`, `discontinue`, `retire`, `cost_change`, `agent_capture`, `revoke_token`, `denied`, `issue_scan_ticket`, `self_capture` y `cancel_scan_ticket` (P-15); `transfer`, `scan_alert`, `dispute_transfer`, `resolve_transfer` y `assign_inventory_code` (P-17, migración `0010`); `review_scan_alert` (P-17, migración `0011`) |
| `before` | JSONField | Valores anteriores |
| `after` | JSONField | Valores nuevos. En capturas con software, solo el resumen de 4.7 (P-18) |
| `reason` | CharField(250) | Opcional |
| `user` | FK `User` | `SET_NULL` |
| `capture_device` | FK `CaptureDevice` | Opcional |
| `capture_ticket` | FK `CaptureTicket` | Opcional (P-15) |
| `created_at` | DateTimeField | Indexado |
| `ip_address` | GenericIPAddressField | Opcional |
| `user_agent` | CharField(300) | Opcional |

**Índices:** `(entity_type, entity_id)`, `created_at`, `user`.

## 9. Cambios en modelos existentes

| Modelo | Cambio | Motivo |
|---|---|---|
| `Employee` | Agregar `is_asset_cost_manager = BooleanField(default=False)` | Permiso explícito de costo RF-12; asignable por quien administra roles |
| `Employee` | Exponer el flag en el formulario de empleado/roles | Permitir asignación por usuarios autorizados |
| `Locations` | Sin cambios | P-01: no se agrega jerarquía |
| `Employee.termination_date` | Sin cambio de esquema | P-13: se castea a fecha en reportes |

**No se ejecuta data migration** para `is_asset_cost_manager`: todos los empleados inician en `False` y el permiso se asigna explícitamente desde la administración de roles.

## 10. Migraciones previstas

1. `assets.0001_initial`: catálogos, bodegas, activos, fichas, asignaciones, movimientos, uniformes serializados, proveedores, consumibles, dispositivos de captura y auditoría.
2. `workOrder.XXXX_employee_is_asset_cost_manager`: solo cambio de esquema, sin data migration.
3. `assets.0003_seed_catalogs`: datos semilla de categorías (una por `kind`) y bodegas iniciales (`CENTRAL` y `DISCONTINUED`). La `0002` real añade `ConsumableMovement.direction`.

4. `assets.XXXX_capture_ticket` (P-15): modelo `CaptureTicket`, choice `self_scan` en `ComputerAssetDetail.capture_source` y `AssetVersion.source`, choices de auditoría y FK `AssetAuditLog.capture_ticket`. Solo esquema, sin data migration.
5. `assets.0008_computersoftware` (P-18): modelo `ComputerSoftware`. Solo esquema, sin data migration. 
6. `assets.0009_p17_register_scan_models` (P-17): `device_type` y `peripherals` en la ficha, `AssetAssignment.location` opcional, `purpose`, `pending_payload` y FK opcionales en `CaptureTicket` (`result` pasa a 30 caracteres), modelos `AssetTransfer` e `InventoryCodeSettings` y choices de auditoría. Solo esquema, sin data migration.
7. `assets.0010_p17_audit_actions` (P-17): choices de auditoría del escaneo. Solo esquema.
8. `assets.0011_p17_scan_alert` (P-17, P17-5): campo `Asset.scan_alert` y choice de auditoría `review_scan_alert`. Solo esquema, sin data migration.

No se crean migraciones para `Locations.parent` ni para `Employee.termination_date`.

Las migraciones se aplicarán primero en local y staging; no se editarán migraciones ya aplicadas.

## 11. Diccionario de estados

### Activo (`Asset.status`)

| Estado | Significado | Transiciones permitidas |
|---|---|---|
| `available` | Disponible en bodega | `assigned`, `discontinued`, `retired`, `maintenance` |
| `assigned` | Asignado a empleado | `available`, `discontinued`, `maintenance` |
| `maintenance` | En mantenimiento | `available`, `discontinued` |
| `discontinued` | Descontinuado, no asignable | `retired`, `available` solo con autorización |
| `retired` | Baja definitiva | Ninguna |

### Uniforme

| Estado | Regla |
|---|---|
| `available` | Prenda disponible en bodega, asignable |
| `assigned` | Prenda entregada a un empleado mediante `AssetAssignment` |
| `discontinued` | Prenda retirada del servicio; no asignable |
| `retired` | Baja definitiva; conserva historial |
| Reposición | Cierra la asignación anterior y asigna una nueva prenda; se audita como `replacement` |

### Asignación

| Estado | Regla |
|---|---|
| Activa | `returned_at` nulo; una sola por activo |
| Cerrada | `returned_at` informado; conserva historial |
| Reasignada | Cierra una asignación y crea otra en la misma transacción |

### Consumible

| Movimiento | Efecto |
|---|---|
| `receipt` | Aumenta saldo del lote |
| `consumption` | Disminuye saldo; requiere proyecto/instalación |
| `return` | Aumenta saldo o registra devolución al proveedor |
| `adjustment` | Corrige saldo con motivo y auditoría |

## 12. Pendientes de modelo

- P-05: confirmar si los documentos de vehículo requieren archivos adjuntos o solo metadatos/vencimientos.
- P-07: confirmar formato y reglas del número de inventario físico.
- P-08: confirmar bodegas iniciales y subbodegas.
- P-09: confirmar listado de prendas, tallas, lotes y códigos de uniforme.
- P-10: confirmar listado de vehículos, placas, documentos y responsables.
- P-12: confirmar estrategia de carga inicial.
- P-14: confirmar si `maintenance` aplica solo a vehículos o a todos los activos.
