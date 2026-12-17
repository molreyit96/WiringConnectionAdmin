# utils: helpers compartidos (tarifas, correo Brevo) y filtros de plantilla

> Generado a partir del código de la rama feature/asset-inventory (commit 909a582), 2026-12-16. El código prevalece si hay diferencias.

## Propósito

El paquete `app/utils/` no es una app Django, porque no está en `INSTALLED_APPS` ([app/app/settings.py:42](../../app/app/settings.py#L42)). Es un paquete Python que importan otras apps y tiene dos módulos:

- `rates.py`: resuelve la tarifa por hora de un empleado. Usa la tarifa de la locación si existe y, si no, la del empleado ([app/utils/rates.py:13](../../app/utils/rates.py#L13)).
- `email.py`: envía correo y verifica remitentes y entregas con la API HTTP de Brevo. Sustituye el envío por SMTP, que estaba bloqueado en el hosting ([app/utils/email.py:51](../../app/utils/email.py#L51), [app/utils/email.py:312](../../app/utils/email.py#L312)).

`__init__.py` está vacío ([app/utils/__init__.py](../../app/utils/__init__.py)).

Además, `app/app/templatetags/custom_filters.py` define el filtro `get_signature_base64` ([app/app/templatetags/custom_filters.py:7](../../app/app/templatetags/custom_filters.py#L7)). En la práctica no se usa (ver Riesgos).

## Pantallas (No aplica — puntos de uso)

Este módulo no tiene URLs ni vistas propias. Estos son sus puntos de uso:

| Punto de uso (vista) | Ruta | Helper |
|---|---|---|
| `password_reset_request` ([app/authentication/views.py:279](../../app/authentication/views.py#L279)) | `forgot-password/` ([app/app/urls.py:208](../../app/app/urls.py#L208)) | `send_email_via_brevo` ([app/authentication/views.py:292](../../app/authentication/views.py#L292)) |
| `send_recap_brevo` ([app/workOrder/views.py:6464](../../app/workOrder/views.py#L6464)) | `send_recap/<perID>` ([app/app/urls.py:106](../../app/app/urls.py#L106)) | verificación de remitente, `send_email_via_brevo_with_attachment` y `confirm_delivery_or_reject` ([app/workOrder/views.py:6486](../../app/workOrder/views.py#L6486)-[6534](../../app/workOrder/views.py#L6534)) |
| `send_recap_emp_brevo` ([app/workOrder/views.py:6555](../../app/workOrder/views.py#L6555)) | `send_recap_emp/<perID>/<empID>` ([app/app/urls.py:107](../../app/app/urls.py#L107)) | los mismos ([app/workOrder/views.py:6568](../../app/workOrder/views.py#L6568)-[6618](../../app/workOrder/views.py#L6618)) |
| `reject_timesheet` (mobile) ([app/mobile/views.py:2166](../../app/mobile/views.py#L2166)) | `/mobile/reject_timesheet/<id>/<origen>` ([app/mobile/urls.py:45](../../app/mobile/urls.py#L45)) | `send_email_via_brevo_with_attachment` ([app/mobile/views.py:2230](../../app/mobile/views.py#L2230)) |
| `approve_timesheet` (mobile) ([app/mobile/views.py:2306](../../app/mobile/views.py#L2306)) | `/mobile/approve_timesheet/<id>` ([app/mobile/urls.py:42](../../app/mobile/urls.py#L42)) | `resolve_employee_rate` ([app/mobile/views.py:2368](../../app/mobile/views.py#L2368)) y `send_email_via_brevo_with_attachment` ([app/mobile/views.py:2566](../../app/mobile/views.py#L2566)) |
| `create_daily_emp` / `update_daily_emp` (web) | ver [workorder-produccion-diaria.md](workorder-produccion-diaria.md) | `resolve_employee_rate` ([app/workOrder/views.py:5390](../../app/workOrder/views.py#L5390), [app/workOrder/views.py:5447](../../app/workOrder/views.py#L5447)) |
| `update_ptp_Emp` (web, función auxiliar) ([app/workOrder/views.py:4920](../../app/workOrder/views.py#L4920)) | — | `resolve_employee_rate` ([app/workOrder/views.py:4971](../../app/workOrder/views.py#L4971)) |
| `create_daily_emp`, `create_daily_emp_sup`, `update_daily_emp`, `update_daily_emp_sup` (mobile) | ver [mobile.md](mobile.md) | `resolve_employee_rate` ([app/mobile/views.py:867](../../app/mobile/views.py#L867), [924](../../app/mobile/views.py#L924), [981](../../app/mobile/views.py#L981), [1043](../../app/mobile/views.py#L1043)) |
| `update_ptp_Emp` (mobile) ([app/mobile/views.py:1697](../../app/mobile/views.py#L1697)) | — | `resolve_employee_rate` ([app/mobile/views.py:1748](../../app/mobile/views.py#L1748)) |

Los imports están en [app/workOrder/views.py:20-21](../../app/workOrder/views.py#L20), [app/mobile/views.py:24-25](../../app/mobile/views.py#L24) y [app/authentication/views.py:12](../../app/authentication/views.py#L12).

## Funciones

| Función | Definición | Qué hace | Usada en |
|---|---|---|---|
| `valid_rate(value)` | [app/utils/rates.py:1](../../app/utils/rates.py#L1) | Normaliza una tarifa. Devuelve `None` si el valor es `None`, una cadena vacía, no numérico o `<= 0`. Si no, devuelve un `float` redondeado a 2 decimales ([L2-10](../../app/utils/rates.py#L2)). Es una función pura, sin efectos secundarios. | Solo dentro de `resolve_employee_rate` ([app/utils/rates.py:14](../../app/utils/rates.py#L14), [L17](../../app/utils/rates.py#L17)). No se importa en ningún otro lugar. |
| `resolve_employee_rate(location, employee)` | [app/utils/rates.py:13](../../app/utils/rates.py#L13) | Devuelve `valid_rate(location.employee_rate)` si es válida; si no, `valid_rate(employee.hourly_rate)`; si tampoco, `None`. Usa `getattr` con valor por defecto, así que acepta `None` como locación o empleado. Es pura. | workOrder [4971](../../app/workOrder/views.py#L4971), [5390](../../app/workOrder/views.py#L5390), [5447](../../app/workOrder/views.py#L5447). mobile [867](../../app/mobile/views.py#L867), [924](../../app/mobile/views.py#L924), [981](../../app/mobile/views.py#L981), [1043](../../app/mobile/views.py#L1043), [1748](../../app/mobile/views.py#L1748), [2368](../../app/mobile/views.py#L2368). Tests [app/workOrder/tests_emp_rate.py:25](../../app/workOrder/tests_emp_rate.py#L25), [627-644](../../app/workOrder/tests_emp_rate.py#L627). |
| `send_email_via_brevo(subject, message, recipient_list, html_message=None)` | [app/utils/email.py:13](../../app/utils/email.py#L13) | Hace un POST a `https://api.brevo.com/v3/smtp/email` con `sender`=`settings.DEFAULT_FROM_EMAIL`, `to`, `subject`, `textContent` y, opcionalmente, `htmlContent` ([L15-24](../../app/utils/email.py#L15)). Lee `BREVO_API_KEY` ([L14](../../app/utils/email.py#L14)). Timeout de 30 s ([L39](../../app/utils/email.py#L39)). Devuelve `(True, "")` o `(False, msg)` con el cuerpo de error de Brevo ([L42-48](../../app/utils/email.py#L42)). Escribe en stdout con `print` los destinatarios y el remitente ([L27-28](../../app/utils/email.py#L27)). | [app/authentication/views.py:292](../../app/authentication/views.py#L292). La vista descarta el valor de retorno. |
| `send_email_via_brevo_with_attachment(subject, message, recipient_list, attachment_paths=None, html_message=None, from_email=None)` | [app/utils/email.py:73](../../app/utils/email.py#L73) | Igual que la anterior, pero acepta `from_email` (por defecto `DEFAULT_FROM_EMAIL`, [L97](../../app/utils/email.py#L97)) y adjuntos. Lee cada archivo del disco y lo codifica en base64 en `attachment[]`. Si falta un archivo, devuelve `(False, "Attachment not found: ...")` sin enviar nada ([L109-120](../../app/utils/email.py#L109)). Mismos `print`, timeout y formato de retorno ([L123-144](../../app/utils/email.py#L123)). | workOrder [6517](../../app/workOrder/views.py#L6517), [6601](../../app/workOrder/views.py#L6601). mobile [2230](../../app/mobile/views.py#L2230), [2566](../../app/mobile/views.py#L2566). |
| `get_brevo_verified_sender_emails()` | [app/utils/email.py:153](../../app/utils/email.py#L153) | Hace un GET a `/v3/senders` y devuelve un `set` en minúsculas con los emails de remitentes que tienen `emailVerified` o `active` ([L173-175](../../app/utils/email.py#L173)). Devuelve `None` si hay cualquier excepción ([L177-181](../../app/utils/email.py#L177)). Lee `BREVO_API_KEY`. Timeout de 30 s. | workOrder [6486](../../app/workOrder/views.py#L6486), [6568](../../app/workOrder/views.py#L6568). |
| `get_brevo_validated_domains()` | [app/utils/email.py:192](../../app/utils/email.py#L192) | Hace un GET a `/v3/senders/domains` y devuelve un `set` con los `domain_name` que tienen `authenticated == True` ([L209-215](../../app/utils/email.py#L209)). Devuelve `None` si hay error ([L216-220](../../app/utils/email.py#L216)). | workOrder [6487](../../app/workOrder/views.py#L6487), [6569](../../app/workOrder/views.py#L6569). |
| `sender_is_valid_in_brevo(from_email, verified_senders=None, validated_domains=None)` | [app/utils/email.py:223](../../app/utils/email.py#L223) | Es pura. Devuelve `True` si el email está entre los remitentes verificados o si su dominio está validado. Devuelve `False` si el email está vacío o en cualquier otro caso ([L230-238](../../app/utils/email.py#L230)). | workOrder [6489](../../app/workOrder/views.py#L6489), [6571](../../app/workOrder/views.py#L6571). |
| `check_recent_delivery_status(recipient_email, since_minutes=3)` | [app/utils/email.py:248](../../app/utils/email.py#L248) | Hace un GET a `/v3/smtp/statistics/events?limit=50&email=<destinatario>` ([L259-260](../../app/utils/email.py#L259)). Revisa los eventos de los últimos `since_minutes` minutos: `delivered`, `opened` o `clicked` dan `('delivered','')` y `error` da `('rejected', reason)`. Si no hay eventos concluyentes devuelve `('pending','')`, y si hay una excepción, `(None, msg)` ([L270-289](../../app/utils/email.py#L270)). | Solo dentro de `confirm_delivery_or_reject` ([app/utils/email.py:301](../../app/utils/email.py#L301)). |
| `confirm_delivery_or_reject(recipient_email, max_attempts=5, delay=2)` | [app/utils/email.py:292](../../app/utils/email.py#L292) | Consulta el estado de entrega hasta 5 veces con `time.sleep(2)` entre intentos ([L300-309](../../app/utils/email.py#L300)). Devuelve `(True,'')` si se entregó, `(False, reason)` si Brevo lo rechazó y `(None,'')` si no pudo confirmarlo o si la API falla. | workOrder [6534](../../app/workOrder/views.py#L6534), [6618](../../app/workOrder/views.py#L6618). Solo se llama cuando la verificación del remitente se omitió. |
| `send_email_with_attachment` (comentada) | [app/utils/email.py:318](../../app/utils/email.py#L318) | Versión SMTP antigua. Está comentada y se conserva como referencia ([L312-316](../../app/utils/email.py#L312)). | Ningún uso activo. Solo aparece mencionada en un comentario de [app/mobile/views.py:23](../../app/mobile/views.py#L23). |
| `get_signature_base64(signature_field)` (filtro) | [app/app/templatetags/custom_filters.py:8](../../app/app/templatetags/custom_filters.py#L8) | Si el campo tiene `.path`, abre el archivo con `default_storage` y lo devuelve codificado en base64. Si no tiene `.path` o hay cualquier error, devuelve `''` ([L9-16](../../app/app/templatetags/custom_filters.py#L9)). | Ningún uso. No hay `{% load custom_filters %}` ni `get_signature_base64` en `app/templates/` ni en otros `.html`. Las únicas cargas en templates son `humanize`, `static` y `widget_tweaks`. |

Funciones activas documentadas: 10 (2 en rates, 7 en email, 1 filtro), más una comentada.

### Carga del filtro `custom_filters`

- El paquete `app/app/templatetags/` tiene un archivo `__init.py__` (vacío) en lugar de `__init__.py`.
- Aun así, lo que impide la carga es que el paquete `app` no está en `INSTALLED_APPS` ([app/app/settings.py:42-58](../../app/app/settings.py#L42)) y que `TEMPLATES` no declara `OPTIONS['libraries']` ni `builtins` ([app/app/settings.py:74-90](../../app/app/settings.py#L74)). Django solo descubre librerías de plantillas en las apps instaladas. Por eso un `{% load custom_filters %}` fallaría con `TemplateSyntaxError` (sin confirmar en ejecución).
- Aunque se corrigiera el nombre a `__init__.py`, el filtro seguiría sin poder cargarse mientras `app` no esté en `INSTALLED_APPS`. Un directorio sin `__init__.py` es un *namespace package* en Python 3, así que el nombre mal escrito probablemente no sea, por sí solo, la causa (sin confirmar).
- El modelo relacionado sería `Employee.signature` (`ImageField`) ([app/workOrder/models.py:65](../../app/workOrder/models.py#L65)).

## Modelos

No aplica: `utils` no define modelos. Lee atributos de modelos de otros módulos:

- `Locations.employee_rate`, un `DecimalField` que admite nulos ([app/workOrder/models.py:47](../../app/workOrder/models.py#L47)).
- `Employee.hourly_rate`, un `CharField` de texto libre ([app/workOrder/models.py:61](../../app/workOrder/models.py#L61)).

Las vistas que lo llaman escriben `employeeRecap.mailingDate` y `DailyEmployee.emp_rate` / `DailyMobEmployee.emp_rate`. Ver [workorder-payroll.md](workorder-payroll.md) y [mobile.md](mobile.md).

## Roles con acceso

No aplica. Son helpers internos sin control de acceso propio. Los usuarios los disparan indirectamente así:

- **Cualquier visitante, sin autenticar**: el formulario `forgot-password/` envía el correo de restablecimiento ([app/authentication/views.py:279-296](../../app/authentication/views.py#L279)). Ver [authentication.md](authentication.md).
- **Usuario autenticado**: `send_recap_brevo` y `send_recap_emp_brevo` solo tienen `@login_required` ([app/workOrder/views.py:6463](../../app/workOrder/views.py#L6463), [6554](../../app/workOrder/views.py#L6554)). En el cuerpo no se ve ninguna verificación de banderas de rol. Ver [workorder-payroll.md](workorder-payroll.md).
- **Supervisor o aprobador mobile**: `approve_timesheet` tiene `@login_required` ([app/mobile/views.py:2304](../../app/mobile/views.py#L2304)). `reject_timesheet` no tiene decorador `@login_required` en su definición ([app/mobile/views.py:2166](../../app/mobile/views.py#L2166)). Ver [mobile.md](mobile.md).
- **Quien registra empleados en un daily (web o mobile)**: dispara `resolve_employee_rate`. Ver [workorder-produccion-diaria.md](workorder-produccion-diaria.md) y [mobile.md](mobile.md).

## Reglas de negocio

1. **Prioridad de la tarifa**: primero la tarifa de la locación y, si no, la tarifa por hora del empleado. Solo se aceptan valores `> 0` ([app/utils/rates.py:10](../../app/utils/rates.py#L10), [L14-17](../../app/utils/rates.py#L14)).
2. **Empleado sin tarifa válida**: al agregar o editar un empleado en un daily, si `resolve_employee_rate` devuelve `None`, el formulario se rechaza con "Employee must have a valid hourly rate." ([app/workOrder/views.py:5391-5392](../../app/workOrder/views.py#L5391), [app/mobile/views.py:868-869](../../app/mobile/views.py#L868)).
3. **Tarifa de respaldo en el cálculo de pago**: en `update_ptp_Emp`, si `emp_rate` del renglón es `<= 0`, se usa la tarifa resuelta y se guarda en el renglón ([app/workOrder/views.py:4969-4974](../../app/workOrder/views.py#L4969), [app/mobile/views.py:1748](../../app/mobile/views.py#L1748)).
4. **Aprobación mobile**: los renglones sin tarifa se completan con la tarifa resuelta. Si no hay tarifa y el daily no tiene ítems, se bloquea la aprobación ([app/mobile/views.py:2364-2376](../../app/mobile/views.py#L2364)).
5. **Remitente de los recaps**: se usa el correo del `User` de Django. Si no hay, el del `Employee` vinculado, y si tampoco, `DEFAULT_FROM_EMAIL` (`get_sender_email_for_recap`, [app/workOrder/views.py:6445](../../app/workOrder/views.py#L6445)).
6. **Verificación previa del remitente**: si las dos consultas a Brevo responden y el remitente no es válido, se aborta con una alerta. Si alguna falla (`None`), se envía igual (`verification_skipped`) ([app/workOrder/views.py:6486-6492](../../app/workOrder/views.py#L6486)).
7. **Confirmación de entrega**: solo cuando `verification_skipped` es verdadero. Un rechazo confirmado impide registrar `mailingDate`. Si la entrega queda sin confirmar (`None`), se considera aceptada ([app/workOrder/views.py:6532-6541](../../app/workOrder/views.py#L6532)).
8. **Adjunto faltante en recaps**: si el PDF no está en disco, se regenera antes de enviarlo ([app/workOrder/views.py:6506-6513](../../app/workOrder/views.py#L6506)). En `utils`, un adjunto inexistente cancela el envío ([app/utils/email.py:118-119](../../app/utils/email.py#L118)).
9. **Éxito del envío**: se interpreta como éxito cualquier respuesta que no lance excepción en `urlopen` ([app/utils/email.py:39-41](../../app/utils/email.py#L39)). El comentario de [L66](../../app/utils/email.py#L66) dice "201 = éxito", pero el código no compara el código de estado.

## Conexión con otros módulos

- [authentication.md](authentication.md): restablecimiento de contraseña con `send_email_via_brevo`.
- [workorder-payroll.md](workorder-payroll.md): envío de recaps por período o por empleado, y `mailingDate`.
- [workorder-produccion-diaria.md](workorder-produccion-diaria.md): `resolve_employee_rate` en daily web y en `update_ptp_Emp`.
- [mobile.md](mobile.md): tarifas en `DailyMob` y correos de rechazo y aprobación de timesheets.
- [workorder-catalogos.md](workorder-catalogos.md): origen de `Locations.employee_rate`, `Employee.hourly_rate` y `Employee.signature`.
- [workorder-facturacion.md](workorder-facturacion.md): la facturación lee el snapshot `emp_rate` que llena este helper (sin confirmar si factura llama a `utils` directamente; el grep no encuentra ninguna otra llamada).
- [assets.md](assets.md) y [workorder-ordenes.md](workorder-ordenes.md): no usan `utils`.

## Riesgos

1. **Posible filtración de un secreto en un mensaje de error**: el `except` de `send_recap_emp_brevo` concatena `settings.EMAIL_HOST_PASSWORD` en el mensaje que se muestra al usuario ([app/workOrder/views.py:6632](../../app/workOrder/views.py#L6632)). `settings.py` no define `EMAIL_HOST_PASSWORD` (el grep no lo encuentra), así que el propio handler lanzaría `AttributeError` y daría un error 500. Si algún día se define, la contraseña se mostraría en pantalla.
2. **Bloqueo largo del worker**: cada llamada HTTP tiene un timeout de 30 s ([app/utils/email.py:39](../../app/utils/email.py#L39), [L163](../../app/utils/email.py#L163), [L205](../../app/utils/email.py#L205), [L267](../../app/utils/email.py#L267)). `confirm_delivery_or_reject` hace hasta 5 consultas con `sleep(2)` ([L300-308](../../app/utils/email.py#L300)) por cada destinatario, de forma síncrona dentro del loop de recaps ([app/workOrder/views.py:6496](../../app/workOrder/views.py#L6496)-[6534](../../app/workOrder/views.py#L6534)). Con muchos empleados, la petición puede superar el timeout de uWSGI o nginx (sin confirmar el valor configurado).
3. **Errores de envío ignorados en mobile**: en `reject_timesheet` y `approve_timesheet`, `is_error` nunca pasa a `True` ([app/mobile/views.py:2202](../../app/mobile/views.py#L2202), [2241](../../app/mobile/views.py#L2241), [2360](../../app/mobile/views.py#L2360), [2577](../../app/mobile/views.py#L2577)), y `errorMessage` se concatena consigo mismo ([2237](../../app/mobile/views.py#L2237), [2573](../../app/mobile/views.py#L2573)). Los fallos de Brevo no llegan al usuario. En el reset de contraseña, el retorno se descarta por completo ([app/authentication/views.py:292](../../app/authentication/views.py#L292)).
4. **Datos personales en los logs**: `print` escribe en stdout los destinatarios, el remitente y el cuerpo completo de los errores de Brevo ([app/utils/email.py:27](../../app/utils/email.py#L27), [L44](../../app/utils/email.py#L44), [L123](../../app/utils/email.py#L123), [L140](../../app/utils/email.py#L140), [L288](../../app/utils/email.py#L288)). El cuerpo del error de Brevo también llega a la pantalla ([app/workOrder/views.py:6549](../../app/workOrder/views.py#L6549)). Además, un comentario de [app/workOrder/views.py:6446-6455](../../app/workOrder/views.py#L6446) contiene correos reales de personas, que no se reproducen aquí.
5. **Confirmación de entrega imprecisa**: los eventos se filtran por destinatario y por una ventana de 3 minutos, no por el `messageId` del envío ([app/utils/email.py:259-285](../../app/utils/email.py#L259)). Un evento de otro correo al mismo destinatario puede dar un falso "delivered" o un falso "rejected". El resultado `None` se trata como enviado ([app/workOrder/views.py:6535-6541](../../app/workOrder/views.py#L6535)).
6. **API key vacía**: si falta `BREVO_API_KEY`, se usa `""` ([app/utils/email.py:14](../../app/utils/email.py#L14)) y no se avisa antes de llamar. Las consultas de verificación devuelven `None`, así que la verificación se omite en silencio y se envía igual ([app/workOrder/views.py:6488](../../app/workOrder/views.py#L6488)).
7. **Tarifa almacenada como texto**: `Employee.hourly_rate` es un `CharField` ([app/workOrder/models.py:61](../../app/workOrder/models.py#L61)). Un valor como `"$20"` o `"20/h"` se descarta en silencio y se convierte en `None` ([app/utils/rates.py:6-9](../../app/utils/rates.py#L6)). Además, la tarifa se devuelve como `float`, no como `Decimal`.
8. **Código muerto o roto**: el filtro `get_signature_base64` no se puede cargar y no se usa (ver la sección sobre la carga del filtro). La función SMTP antigua sigue en el archivo como comentario ([app/utils/email.py:318-368](../../app/utils/email.py#L318)). `send_email_via_brevo` y `send_email_via_brevo_with_attachment` duplican la lógica de la petición HTTP.
9. **Sin pruebas de email**: no hay pruebas para `utils/email.py` (el grep no encuentra imports en archivos `tests*`). Las únicas pruebas de `utils` cubren `resolve_employee_rate` ([app/workOrder/tests_emp_rate.py:625-644](../../app/workOrder/tests_emp_rate.py#L625)).

## Sin confirmar

- Que `{% load custom_filters %}` lance `TemplateSyntaxError` en ejecución. Se deduce de `INSTALLED_APPS` y `TEMPLATES`, pero no se ejecutó.
- Que el nombre `__init.py__` por sí solo impida la carga del filtro. Probablemente no la impide, porque sería un *namespace package*. Lo decisivo es que `app` no está instalada.
- El timeout configurado en uWSGI o nginx frente a la duración máxima del envío de recaps.
- El formato exacto de las fechas de eventos de Brevo y su compatibilidad con `datetime.fromisoformat` en Python 3.9 ([app/utils/email.py:276](../../app/utils/email.py#L276)).
- Si `reject_timesheet` tiene algún control de autenticación fuera del decorador, por ejemplo dentro de `_closed_period_guard` ([app/mobile/views.py:2173](../../app/mobile/views.py#L2173)).
- Si la facturación usa algún helper de `utils` de forma indirecta.
