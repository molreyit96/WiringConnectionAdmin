# Autenticación, página de inicio y configuración del proyecto

> Generado a partir del código de la rama feature/asset-inventory (commit 909a582), 2026-12-16. El código prevalece si hay diferencias.

## Propósito

La app `authentication` cubre el inicio y cierre de sesión, la recuperación de contraseña por correo, el cambio de contraseña del usuario autenticado y la página de inicio (dashboard) según el rol. También aporta el comando `wait_for_db`, que usan el arranque de desarrollo y el de producción. La app no tiene modelos de negocio (solo `Sample`, que es un resto) y declara una sola ruta propia ([app/authentication/urls.py:7](../../app/authentication/urls.py#L7)). Las demás rutas de autenticación están en [app/app/urls.py:192-211](../../app/app/urls.py#L192).

## Pantallas

| URL | Vista | Template | Método(s) | Roles |
|---|---|---|---|---|
| `/` | `authentication.views.home` vía `include('authentication.urls')` ([app/app/urls.py:193](../../app/app/urls.py#L193), [app/authentication/urls.py:7](../../app/authentication/urls.py#L7)) | `home.html` (extiende `index.html`) | GET (la vista no distingue método) | Usuario autenticado ([app/authentication/views.py:110](../../app/authentication/views.py#L110)); si `is_mobile` se redirige a `/mobile/` ([app/authentication/views.py:127-128](../../app/authentication/views.py#L127)) |
| `/home/` | `authentication.views.home` ([app/app/urls.py:195](../../app/app/urls.py#L195)) | `home.html` | GET | Igual que `/` |
| `/login/` | `authentication.views.login` ([app/app/urls.py:207](../../app/app/urls.py#L207)) | `login.html` (extiende `base_index.html`) | GET, POST | Público |
| `/logout/` | `django.contrib.auth.views.LogoutView(next_page='/login/')` ([app/app/urls.py:192](../../app/app/urls.py#L192)) | — (redirige a `/login/`) | GET, POST | Cualquiera; el enlace del navbar usa GET ([app/templates/partials/navbar.html:35](../../app/templates/partials/navbar.html#L35)) |
| `/forgot-password/` | `password_reset_request` ([app/app/urls.py:208](../../app/app/urls.py#L208)) | `password_reset.html` / `password_reset_done.html` | GET, POST | Público |
| `/forgot-password/<uidb64>/<token>/` | `password_reset_confirm` ([app/app/urls.py:209](../../app/app/urls.py#L209)) | `password_reset_confirm.html` / `password_reset_complete.html` | GET, POST | Público, con token válido |
| `/forgot-password/complete/` | `password_reset_request` ([app/app/urls.py:210](../../app/app/urls.py#L210)) | `password_reset.html` | GET, POST | Público. El nombre `password_reset_complete` engaña: vuelve a mostrar el formulario de solicitud |
| `/change-password/` | `change_password` ([app/app/urls.py:211](../../app/app/urls.py#L211)) | `change_password.html` / `change_password_done.html` (extienden `index.html`) | GET, POST | Usuario autenticado ([app/authentication/views.py:331](../../app/authentication/views.py#L331)) |
| `/admin/` | `admin.site.urls` con tema `jazzmin` ([app/app/urls.py:12](../../app/app/urls.py#L12), [app/app/settings.py:52](../../app/app/settings.py#L52)) | Admin de Django | GET, POST | `is_staff` (comportamiento estándar del admin) |
| `/login_audit/` | `workOrder.views.login_audit` ([app/app/urls.py:194](../../app/app/urls.py#L194)) | `login_audit.html` | GET, POST | Solo referencia: ver [workorder-catalogos.md](workorder-catalogos.md) |
| (cualquier 403) | `handler403` → `permission_denied` ([app/app/urls.py:218](../../app/app/urls.py#L218), [app/authentication/views.py:347](../../app/authentication/views.py#L347)) | `403.html` (extiende `index.html`) | Cualquiera | Se usa cuando una vista lanza `PermissionDenied`. Conserva menú y navbar (carga `emp` y `per`), muestra el mensaje de la excepción y ofrece **Go back**, **Home** y, bajo `/assets/`, el dashboard de inventario. Las vistas que devuelven `HttpResponseForbidden` directamente no pasan por aquí |
| `''` (inalcanzable) | `LoginView` con `BootstrapAuthenticationForm` ([app/app/urls.py:196-206](../../app/app/urls.py#L196)) | `login.html` | — | Ninguno: la ruta `''` de la línea 193 la tapa |

## Modelos

| Modelo | Definición | Campos clave | Notas |
|---|---|---|---|
| `Sample` | [app/authentication/models.py:4](../../app/authentication/models.py#L4) | `attachment` (FileField) | Resto sin uso funcional. Está registrado en el admin ([app/authentication/admin.py:5](../../app/authentication/admin.py#L5)). Las migraciones 0002/0003 crean y luego borran un `workOrder` temporal ([app/authentication/migrations/0003_delete_workorder.py:13](../../app/authentication/migrations/0003_delete_workorder.py#L13)) |
| `auth.User` | Django | `username`, `password`, `email`, `is_staff`, `is_active` | Credenciales de login. La recuperación busca usuarios por `email__iexact` ([app/authentication/views.py:283](../../app/authentication/views.py#L283)) |
| `workOrder.Employee` | [app/workOrder/models.py:64](../../app/workOrder/models.py#L64) (`user` OneToOne) | `is_mobile` ([:71](../../app/workOrder/models.py#L71)), `is_read_only` ([:72](../../app/workOrder/models.py#L72)), `is_superAdmin`, `is_admin`, `is_manager`, `is_supervisor`, `Location` | Solo referencia; se detalla en [workorder-catalogos.md](workorder-catalogos.md) |
| `workOrder.logInAudit` | [app/workOrder/models.py:453](../../app/workOrder/models.py#L453) | `operationType`, `operationDetail`, `createdBy`, `EmployeeID`, flags de rol | Lo escribe `logInAuditLog` ([app/workOrder/views.py:4798](../../app/workOrder/views.py#L4798)) al iniciar sesión. Ver [workorder-catalogos.md](workorder-catalogos.md) |
| Sesión de Django | `django.contrib.sessions` ([app/app/settings.py:56](../../app/app/settings.py#L56)) | — | No hay `SESSION_ENGINE` en settings, así que se usa el backend por defecto (base de datos) |

## Roles con acceso

- **Público**: `/login/`, `/forgot-password/*`.
- **Cualquier `User` autenticado**: `/`, `/home/`, `/change-password/`. El login no exige tener `Employee` ni un rol ([app/authentication/views.py:252-266](../../app/authentication/views.py#L252)).
- **`Employee.is_mobile`**: `home` lo redirige a `/mobile/` ([app/authentication/views.py:127-128](../../app/authentication/views.py#L127)). Ver [mobile.md](mobile.md).
- **Contenido de `home` por rol** ([app/authentication/views.py:131-207](../../app/authentication/views.py#L131)):

| Rol | Total de órdenes, payroll, invoice y % | Gráfico de estados 1-5 | Aviso "Pending Dailies" | Aviso "WO Ready to Bill" |
|---|---|---|---|---|
| `is_superAdmin` o `user.is_staff` | Todas las ubicaciones (`calculate_payroll(0)`) ([:131-133](../../app/authentication/views.py#L131)) | Global ([:134-158](../../app/authentication/views.py#L134)) | Solo si además es manager/admin/supervisor | Solo si además es `is_admin` |
| Resto con `Employee.Location` | Solo su `Location` ([:160-162](../../app/authentication/views.py#L160)) | De su ubicación ([:163-187](../../app/authentication/views.py#L163)) | — | — |
| `is_manager` o `is_admin` | — | — | `DailyMob` con `Status` 2 o 3 en su `Location` y en sus `employeeLocation` ([:193-202](../../app/authentication/views.py#L193)) | — |
| `is_supervisor` (si no es manager/admin) | — | — | `DailyMob` con `supervisor` = él mismo y `Status` 2 o 3 ([:203-204](../../app/authentication/views.py#L203)) | — |
| `is_admin` | — | — | — | Órdenes con `Status=7` en sus ubicaciones ([:206-207](../../app/authentication/views.py#L206)) |
| `User` sin `Employee` | Todo en 0 | Vacío | — | — |

- **Menú lateral** (`partials/sidebar.html`, incluido en [app/templates/index.html:70](../../app/templates/index.html#L70)). Solo oculta enlaces en la plantilla; la autorización real la debe hacer cada vista:

| Sección / enlace | Visible para | Cita |
|---|---|---|
| Orders: List, Deleted Orders, upload Orders, Duplicate Orders | `is_superAdmin`, `is_admin`, `is_staff` | [app/templates/partials/sidebar.html:32-47](../../app/templates/partials/sidebar.html#L32) |
| Orders: WOs by Sup | `is_supervisor` | [app/templates/partials/sidebar.html:49-51](../../app/templates/partials/sidebar.html#L49) |
| Asset Inventory (Dashboard, Assets, Uniforms, Vehicles) | Cualquiera con `Employee` o `is_staff` | [app/templates/partials/sidebar.html:57-69](../../app/templates/partials/sidebar.html#L57) |
| Assets: Consumables, Operations, Reports | superAdmin, admin, manager, supervisor, staff | [app/templates/partials/sidebar.html:70-72](../../app/templates/partials/sidebar.html#L70), [:92](../../app/templates/partials/sidebar.html#L92), [:113](../../app/templates/partials/sidebar.html#L113) |
| Assets: Consumable Materials, Cost Permissions, Providers, Setup | superAdmin, admin, staff | [app/templates/partials/sidebar.html:73](../../app/templates/partials/sidebar.html#L73), [:85](../../app/templates/partials/sidebar.html#L85), [:102](../../app/templates/partials/sidebar.html#L102) |
| Assets: My Assets | Cualquiera con `Employee` | [app/templates/partials/sidebar.html:82-84](../../app/templates/partials/sidebar.html#L82) |
| Catalog: Periods | superAdmin, admin, staff | [app/templates/partials/sidebar.html:124-128](../../app/templates/partials/sidebar.html#L124) |
| Catalog: Locations, Employees, Items, Vendors, Subcontractor, Billing Address, Login Audit | superAdmin, staff | [app/templates/partials/sidebar.html:129-136](../../app/templates/partials/sidebar.html#L129) |
| Reports (Daily, WO Activities, Payroll, WO Balance) | superAdmin, admin, staff | [app/templates/partials/sidebar.html:147-153](../../app/templates/partials/sidebar.html#L147) |
| Payroll: Payroll, Payroll Approve | manager, admin, superAdmin, supervisor, staff | [app/templates/partials/sidebar.html:160-166](../../app/templates/partials/sidebar.html#L160) |
| Payroll: Approved Dailies | admin, superAdmin, staff | [app/templates/partials/sidebar.html:167-171](../../app/templates/partials/sidebar.html#L167) |
| Internal PO, Deleted Internal PO | superAdmin, admin, staff | [app/templates/partials/sidebar.html:180-183](../../app/templates/partials/sidebar.html#L180) |

- **Navbar** (`partials/navbar.html`, [app/templates/index.html:75](../../app/templates/index.html#L75)): muestra usuario, empleado, ubicación y semana del periodo activo (enlace a `/payroll/0/0/0/0`), además de Home, Change Password y Logout, para todos ([app/templates/partials/navbar.html:14-36](../../app/templates/partials/navbar.html#L14)).
- **`is_read_only`**: el layout carga `readonly-styles.css` y `readonly-controls.js` ([app/templates/index.html:41-43](../../app/templates/index.html#L41), [:125-127](../../app/templates/index.html#L125)). Es una restricción del lado del cliente.

## Reglas de negocio

1. Un login correcto registra `logInAudit` con `operationType="Log In"` y `"Login Successfull"`, y redirige siempre a `/home/` sin respetar `?next=` ([app/authentication/views.py:256-266](../../app/authentication/views.py#L256)).
2. Un login fallido también se audita, e incluye en `operationDetail` el usuario que se intentó ([app/authentication/views.py:267-272](../../app/authentication/views.py#L267)). Como el request es anónimo, el registro queda sin `Employee` y con `createdBy` vacío ([app/workOrder/views.py:4800](../../app/workOrder/views.py#L4800), [:4827-4836](../../app/workOrder/views.py#L4827)).
3. Las vistas protegidas de esta app redirigen a `/login/` si no hay sesión ([app/authentication/views.py:110](../../app/authentication/views.py#L110), [:331](../../app/authentication/views.py#L331)). `LOGIN_URL` no está definido en settings; cada decorador pasa la URL explícitamente.
4. `home` toma como periodo activo el primero con `status` 1 o 2 ([app/authentication/views.py:114](../../app/authentication/views.py#L114)).
5. Los conteos de estados del home excluyen las órdenes con `linkedOrder` que no están `uploaded`, es decir, las temporales ya vinculadas ([app/authentication/views.py:134](../../app/authentication/views.py#L134)). Ver [workorder-ordenes.md](workorder-ordenes.md).
6. `calculate_payroll` suma `payout` de `DailyEmployee` y `quantity*price` de `DailyItem` sobre `Daily` web del periodo activo, y calcula el % payroll/invoice ([app/authentication/views.py:19-100](../../app/authentication/views.py#L19)). No incluye `DailyMob`. Ver [workorder-payroll.md](workorder-payroll.md).
7. La recuperación de contraseña siempre muestra `password_reset_done.html`, exista o no el correo (no permite enumerar usuarios). Envía un enlace a cada `User` con ese email, sin distinguir mayúsculas ([app/authentication/views.py:279-297](../../app/authentication/views.py#L279)).
8. El enlace de reset usa `default_token_generator` y `urlsafe_base64` del pk ([app/authentication/views.py:285-289](../../app/authentication/views.py#L285)). El token se valida en GET y en POST ([app/authentication/views.py:308](../../app/authentication/views.py#L308)).
9. El reset y el cambio de contraseña solo comprueban en el servidor que la contraseña no esté vacía y que coincida con la confirmación ([app/authentication/views.py:312](../../app/authentication/views.py#L312), [:336](../../app/authentication/views.py#L336)). El mínimo de 8 caracteres es solo `minlength` en HTML ([app/templates/change_password.html:25](../../app/templates/change_password.html#L25), [app/templates/password_reset_confirm.html:33](../../app/templates/password_reset_confirm.html#L33)).
10. Cambiar la contraseña mantiene la sesión activa gracias a `update_session_auth_hash` ([app/authentication/views.py:339](../../app/authentication/views.py#L339)).
11. `wait_for_db` reintenta `self.check(databases=['default'])` cada segundo sin límite ([app/authentication/management/commands/wait_for_db.py:22-28](../../app/authentication/management/commands/wait_for_db.py#L22)). Se ejecuta en dev ([docker-compose.yml:8](../../docker-compose.yml#L8)) y en prod ([scripts/run.sh:5](../../scripts/run.sh#L5)).

## Configuración del proyecto relevante

| Ajuste | Valor / origen | Cita |
|---|---|---|
| `SECRET_KEY` | Variable de entorno, sin valor por defecto | [app/app/settings.py:31](../../app/app/settings.py#L31) |
| `DEBUG` | `bool(int(DEBUG))`, por defecto 0. En dev vale 1 ([docker-compose.yml:17](../../docker-compose.yml#L17)); en prod no se pasa ([docker-compose-deploy.yml:10-25](../../docker-compose-deploy.yml#L10)) | [app/app/settings.py:34](../../app/app/settings.py#L34) |
| `ALLOWED_HOSTS` | Lista separada por comas desde el entorno | [app/app/settings.py:36-35](../../app/app/settings.py#L36) |
| `DEFAULT_FROM_EMAIL` | Entorno. Es el único ajuste de correo que lee settings; lo usa Brevo ([app/utils/email.py:15](../../app/utils/email.py#L15)) | [app/app/settings.py:45](../../app/app/settings.py#L45) |
| `INSTALLED_APPS` | `jazzmin`, contrib, `authentication`, `workOrder`, `assets`, `mobile`, `import_export`, `sequences`, `humanize`, `widget_tweaks`, `xhtml2pdf` | [app/app/settings.py:51-59](../../app/app/settings.py#L51) |
| `MIDDLEWARE` | Security, Session, Common, Csrf, Auth, `app.middleware.SetCurrentUserMiddleware`, Messages, XFrameOptions | [app/app/settings.py:70-70](../../app/app/settings.py#L70) |
| `SetCurrentUserMiddleware` | Ejecuta `set_config('app.current_user', ...)` por request; ver [mobile.md](mobile.md) | [app/app/middleware.py:4](../../app/app/middleware.py#L4) |
| Templates | `DIRS=app/templates` + `APP_DIRS=True`. `templates/index.html` (el layout) tiene prioridad sobre `authentication/templates/index.html` | [app/app/settings.py:86-80](../../app/app/settings.py#L86) |
| Base de datos | PostgreSQL con `DB_HOST/NAME/USER/PASS` | [app/app/settings.py:107-106](../../app/app/settings.py#L107) |
| `AUTH_PASSWORD_VALIDATORS` | Los cuatro estándar. Las vistas propias de reset y cambio no los aplican | [app/app/settings.py:121-125](../../app/app/settings.py#L121) |
| Zona horaria | `America/Los_Angeles`, `USE_TZ=True` | [app/app/settings.py:141-134](../../app/app/settings.py#L141) |
| `STATIC_URL` / `STATIC_ROOT` | `/static/static/`; `os.path.join(BASE_DIR,'/vol/web/static')` resuelve a `/vol/web/static` porque la ruta es absoluta | [app/app/settings.py:149](../../app/app/settings.py#L149), [:171](../../app/app/settings.py#L171) |
| `MEDIA_URL` / `MEDIA_ROOT` | DEBUG: `/media/` → `app/media`. Prod: `/static/media/` → `/vol/web/media` | [app/app/settings.py:158-154](../../app/app/settings.py#L158) |
| Servir media | Django solo con DEBUG ([app/app/urls.py:218-219](../../app/app/urls.py#L218)). En prod, nginx sirve `/static` desde `/vol/static` sin autenticación ([proxy/default.conf.tpl:11-12](../../proxy/default.conf.tpl#L11)) | — |
| Sesión, CSRF, HTTPS | No se definen `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_SSL_REDIRECT`, `SECURE_HSTS_*`, `CSRF_TRUSTED_ORIGINS`, `SESSION_COOKIE_AGE` ni `LOGIN_URL`: rigen los valores por defecto de Django 4.0 | `grep` sin resultados en [app/app/settings.py](../../app/app/settings.py) |
| Prod | uWSGI en `:9000` ([scripts/run.sh:9](../../scripts/run.sh#L9)) detrás de nginx, que publica `80:8000` ([docker-compose-deploy.yml:47](../../docker-compose-deploy.yml#L47)) | — |

## Conexión con otros módulos

- [workorder-catalogos.md](workorder-catalogos.md): `Employee` (roles y ubicación), `employeeLocation`, `logInAudit`, `logInAuditLog` y la pantalla `/login_audit/`.
- [workorder-ordenes.md](workorder-ordenes.md): conteo de `workOrder` por `Status` y por `linkedOrder` en el home.
- [workorder-payroll.md](workorder-payroll.md): periodo activo (`period.status` 1/2) y `calculate_payroll` sobre `Daily`/`DailyEmployee`/`DailyItem`.
- [workorder-produccion-diaria.md](workorder-produccion-diaria.md): `Daily` y `DailyItem` que usa `calculate_payroll`.
- [workorder-facturacion.md](workorder-facturacion.md): aviso de órdenes en `Status=7` (Ready to Bill).
- [mobile.md](mobile.md): redirección de `is_mobile` a `/mobile/`, conteo de `DailyMob` pendientes, `SetCurrentUserMiddleware`.
- [assets.md](assets.md): el menú "Asset Inventory" del sidebar.
- [utils.md](utils.md): `send_email_via_brevo`, que envía el correo de recuperación ([app/authentication/views.py:12](../../app/authentication/views.py#L12), [:292-296](../../app/authentication/views.py#L292)).

## Riesgos

1. **Producción solo por HTTP.** nginx escucha sin TLS y se publica en el puerto 80 ([proxy/default.conf.tpl:2](../../proxy/default.conf.tpl#L2), [docker-compose-deploy.yml:47](../../docker-compose-deploy.yml#L47)). No hay cookies `Secure` ni HSTS en settings, así que las credenciales y la cookie de sesión viajan en claro, salvo que haya terminación TLS fuera de este repo (sin confirmar). El enlace de reset se arma con `build_absolute_uri`, que con este proxy genera `http://` ([app/authentication/views.py:287](../../app/authentication/views.py#L287)).
2. **Login sin protección contra fuerza bruta**: no hay límite de intentos, bloqueo ni captcha ([app/authentication/views.py:246-276](../../app/authentication/views.py#L246)).
3. **Cambio de contraseña sin pedir la actual**: con una sesión robada o abierta se puede cambiar la contraseña y tomar la cuenta ([app/authentication/views.py:332-339](../../app/authentication/views.py#L332)).
4. **No se validan las contraseñas en el servidor**: `set_password` se llama sin `validate_password`, así que `AUTH_PASSWORD_VALIDATORS` no aplica. El límite de 8 caracteres es solo HTML y se puede saltar ([app/authentication/views.py:312-314](../../app/authentication/views.py#L312), [:336-338](../../app/authentication/views.py#L336)).
5. **El reset envía a todos los usuarios con el mismo email** y el enlace va a `recipient_list=[email]` tal como se escribió en el formulario ([app/authentication/views.py:283-296](../../app/authentication/views.py#L283)). Si varias cuentas comparten correo, una sola persona recibe los enlaces de todas.
6. **`home` falla con 500 si el `Employee` no tiene `Location`**: `emp.Location.LocationID` se lee sin comprobar `None` para cualquier rol que no sea mobile ([app/authentication/views.py:196](../../app/authentication/views.py#L196)), aunque la rama anterior sí lo comprueba ([:160](../../app/authentication/views.py#L160)).
7. **Rutas `''` duplicadas**: la `LoginView` de [app/app/urls.py:196-206](../../app/app/urls.py#L196) nunca se alcanza y `BootstrapAuthenticationForm` es código muerto. `home` se registra dos veces con `name="home"` ([app/app/urls.py:193](../../app/app/urls.py#L193), [:195](../../app/app/urls.py#L195)).
8. **Logout por GET**: el enlace del navbar ([app/templates/partials/navbar.html:35](../../app/templates/partials/navbar.html#L35)) permite cerrar la sesión de alguien con un enlace o imagen externa (logout CSRF, impacto bajo). En Django 4.1+ el logout por GET está deprecado.
9. **Menú y modo solo lectura del lado del cliente**: el sidebar oculta enlaces por rol y `is_read_only` se aplica con CSS/JS ([app/templates/index.html:41-43](../../app/templates/index.html#L41), [:125-127](../../app/templates/index.html#L125)). La protección real depende de cada vista (sin confirmar en este archivo). Además, el layout escribe el email y los flags del empleado en JavaScript ([app/templates/index.html:51-58](../../app/templates/index.html#L51)).
10. **`change_password` no pasa `emp` ni `per` al contexto**, así que el layout `index.html` muestra el menú vacío para quien no es staff ([app/authentication/views.py:340-345](../../app/authentication/views.py#L340)).
11. **Media pública en producción**: nginx sirve `/static` (que incluye `/static/media/`) sin autenticación ([proxy/default.conf.tpl:11-12](../../proxy/default.conf.tpl#L11), [app/app/settings.py:162-154](../../app/app/settings.py#L162)). Cualquier archivo subido es accesible si se conoce su URL. Qué archivos sensibles hay ahí está sin confirmar.
12. **`.env.sample` versionado con valores no vacíos** en `EMAIL_HOST_USER` y `EMAIL_HOST_PASSWORD` ([.env.sample:8](../../.env.sample#L8), [.env.sample:11](../../.env.sample#L11)). Si son credenciales reales, deben rotarse (sin confirmar). Los valores no se reproducen aquí.
13. **Mensaje de error que intenta mostrar la contraseña SMTP**: `send_recap_emp_brevo` concatena `settings.EMAIL_HOST_PASSWORD` en la respuesta ([app/workOrder/views.py:6632](../../app/workOrder/views.py#L6632)). Settings no define ese atributo, así que hoy el `except` provocaría un `AttributeError` (500). Si alguien lo define, la contraseña se mostraría al usuario.
14. **Imports sobrantes**: `from turtle import home` ([app/authentication/urls.py:1](../../app/authentication/urls.py#L1)), `pyexpat` ([app/authentication/models.py:1](../../app/authentication/models.py#L1)), `lib2to3` y `sqlite3` ([app/authentication/management/commands/wait_for_db.py:6-7](../../app/authentication/management/commands/wait_for_db.py#L6)). `turtle` depende de `tkinter`; si la imagen no lo trae, falla la carga de URLs (sin confirmar).
15. **`wait_for_db` sin timeout**: si la base nunca responde, el contenedor queda colgado sin fallar ([app/authentication/management/commands/wait_for_db.py:22-28](../../app/authentication/management/commands/wait_for_db.py#L22)).
16. **El login ignora `next`** y siempre redirige a `/home/` ([app/authentication/views.py:266](../../app/authentication/views.py#L266)). No hay open redirect, pero se pierde la URL de origen.

## Sin confirmar

- Si existe terminación TLS (balanceador, Cloudflare, etc.) delante del nginx de `proxy/`: no aparece en el repositorio.
- Si las credenciales de correo con valor en `.env.sample` son reales.
- Si `tkinter` está en la imagen `python:3.9-alpine3.13` ([Dockerfile:1](../../Dockerfile#L1)) para que `from turtle import home` no falle. Como la app arranca, probablemente sí, pero no se verificó.
- Si cada vista enlazada en el menú valida el rol en el servidor (lo cubren los demás archivos de `docs/contexto/`).
- Qué archivos sensibles quedan expuestos en `/static/media/` en producción.
- El tiempo de expiración del token de reset y de la sesión: no hay ajuste explícito, así que se asumen los valores por defecto de Django 4.0 (3 días y 2 semanas).
