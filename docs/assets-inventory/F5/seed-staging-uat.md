# Seed de staging/UAT

Comando idempotente para preparar datos de prueba de staging/UAT del módulo de Inventario de Activos.

Los catálogos base (categorías y bodegas central y de descontinuados) no dependen de este comando: los crea la migración `assets.0003_seed_catalogs` al correr `migrate`. Este comando es solo para entornos de prueba.

## Uso

```bash
cd app
ASSETS_UAT_SEED_PASSWORD='<password-seguro>' \
  python manage.py seed_assets_uat --confirm
```

Para pruebas de volumen:

```bash
ASSETS_UAT_SEED_PASSWORD='<password-seguro>' \
  python manage.py seed_assets_uat --confirm --volume-assets 1000
```

`--password` también está disponible, pero se recomienda la variable de entorno para evitar dejar la contraseña en el historial del shell.

Sin `--confirm` el comando no escribe nada. Si no se entrega contraseña, los usuarios nuevos quedan con contraseña inutilizable.

## Qué crea

- Localizaciones `9001` UAT North, `9002` UAT South y `9003` UAT Additional.
- Usuarios `uat.superadmin`, `uat.admin`, `uat.manager`, `uat.supervisor`, `uat.user` y `uat.readonly`, con sus empleados y permisos.
- Empleados inactivos válidos/inválidos con activos asignados para pruebas de negocio.
- Bodegas secundaria y de descontinuados UAT. Como bodega central reutiliza la central activa existente (la `CENTRAL` que siembra la migración `assets.0003_seed_catalogs`); solo crea `UAT-CENTRAL` si no hay ninguna.
- Categorías computer, tablet, peripheral, furniture, uniform y vehicle.
- Activos completos, incompletos, sin serial, inventario manual, descontinuado, retirado, asignados y con bodega secundaria.
- Vehículo con documentos próximos a vencer.
- Uniformes disponibles, asignados y reemplazados entre tallas/lotes.
- Proveedores A/B, consumibles con stock bajo/suficiente, movimientos de recepción, consumo, devolución y ajuste.
- Proyecto `UAT-PRJ`, dispositivo de captura activo y dispositivo revocado.
- Opcionalmente, activos `UAT-VOL-*` para pruebas de performance.

## Idempotencia

El comando usa códigos determinísticos `UAT-*`. Se puede ejecutar nuevamente sin duplicar usuarios, activos, movimientos, uniformes ni consumibles.

El dispositivo de captura activo rota su token en cada ejecución y el token nuevo vence a los 30 días. El comando imprime el token al final; actualizar el agente de captura con el valor impreso.

## Verificación

```bash
cd app
python manage.py test assets.tests_uat_seed --verbosity 1
```

La suite verifica creación de datos, relaciones clave, movimientos de consumibles, dispositivo activo/revocado e idempotencia al ejecutar el seed dos veces.

## Seguridad

- Ejecutar solo contra la base de staging/UAT, nunca producción.
- El comando no elimina ni reinicia datos existentes; reutiliza los códigos `UAT-*`.
- Guardar el token de captura de forma segura y rotarlo si queda expuesto.
- Cambiar las contraseñas UAT si el entorno deja de ser temporal.
