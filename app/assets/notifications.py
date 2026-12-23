import logging
import os

from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from utils.email import send_email_via_brevo
from workOrder.models import Employee

logger = logging.getLogger(__name__)


def _employee_email(employee):
    if not employee:
        return ''
    correo = (employee.email or '').strip()
    if not correo and employee.user_id:
        correo = (employee.user.email or '').strip()
    return correo


def _employee_name(employee):
    return f'{employee.first_name} {employee.last_name}'.strip()


def asset_manager_emails():
    correos = []
    administradores = Employee.objects.select_related('user').filter(
        Q(is_superAdmin=True) | Q(is_admin=True),
        is_active=True,
        is_read_only=False,
        user__is_active=True,
    )
    for employee in administradores:
        correos.append(_employee_email(employee))
    correos.extend(
        User.objects.filter(is_staff=True, is_active=True)
        .exclude(email='')
        .values_list('email', flat=True)
    )
    vistos = set()
    destinatarios = []
    for correo in correos:
        clave = (correo or '').strip().lower()
        if clave and clave not in vistos:
            vistos.add(clave)
            destinatarios.append(correo.strip())
    return destinatarios


def _absolute_url(request, name, *args):
    ruta = reverse(name, args=args)
    if request is None:
        return ruta
    return request.build_absolute_uri(ruta)


def _asset_label(asset):
    partes = [asset.name]
    if asset.serial_number:
        partes.append(f'serial {asset.serial_number}')
    if asset.inventory_number:
        partes.append(f'inventory {asset.inventory_number}')
    return ' · '.join(partes)


def _send(subject, message, recipients):
    if not recipients:
        logger.info('Asset notification "%s" skipped: no recipients.', subject)
        return
    if not os.environ.get('BREVO_API_KEY'):
        logger.warning('Asset notification "%s" skipped: BREVO_API_KEY is not set.', subject)
        return
    enviado, error = send_email_via_brevo(subject, message, recipients)
    if not enviado:
        logger.error('Asset notification "%s" failed: %s', subject, error)


def _after_commit(subject, message, recipients):
    transaction.on_commit(lambda: _send(subject, message, recipients))


def transfer_to_previous_holder(transfer, request=None):
    anterior = transfer.from_assignment.employee
    nuevo = transfer.to_assignment.employee
    correo = _employee_email(anterior)
    if not correo:
        logger.info('Transfer %s: the previous holder has no email.', transfer.pk)
        return
    limite = timezone.localtime(transfer.dispute_deadline()).strftime('%Y-%m-%d %H:%M')
    mensaje = (
        f'Hello {_employee_name(anterior)},\n\n'
        f'The computer {_asset_label(transfer.asset)} was transferred to {_employee_name(nuevo)} '
        f'after they scanned it.\n\n'
        f'If this is wrong, open My Assets and use "Dispute transfer" before {limite}:\n'
        f'{_absolute_url(request, "assets:my_assets")}\n'
    )
    _after_commit(f'Your computer was transferred to {_employee_name(nuevo)}', mensaje, [correo])


def scan_alert_to_managers(asset, alert, employee, request=None):
    mensaje = (
        f'The computer {_asset_label(asset)} was marked as {alert} and was assigned by scan '
        f'to {_employee_name(employee)}.\n\n'
        f'Review it and mark the alert as reviewed:\n'
        f'{_absolute_url(request, "assets:asset_detail", asset.pk)}\n'
    )
    _after_commit(f'Scan alert: {asset.name} was {alert}', mensaje, asset_manager_emails())


def dispute_to_managers(transfer, request=None):
    anterior = transfer.from_assignment.employee
    nuevo = transfer.to_assignment.employee
    mensaje = (
        f'{_employee_name(anterior)} disputed the transfer of {_asset_label(transfer.asset)} '
        f'to {_employee_name(nuevo)}.\n\n'
        f'Reason: {transfer.dispute_reason}\n\n'
        f'Confirm or revert the transfer:\n'
        f'{_absolute_url(request, "assets:transfer_resolve", transfer.pk)}\n'
    )
    _after_commit(f'Transfer disputed: {transfer.asset.name}', mensaje, asset_manager_emails())


def resolution_to_holders(transfer, request=None):
    anterior = transfer.from_assignment.employee
    nuevo = transfer.to_assignment.employee
    if transfer.status == 'reverted':
        asunto = f'Transfer reverted: {transfer.asset.name}'
        resultado = f'The transfer was reverted. The computer is assigned again to {_employee_name(anterior)}.'
    elif transfer.status == 'closed':
        asunto = f'Transfer dispute closed: {transfer.asset.name}'
        resultado = 'The dispute was closed because the computer changed hands after the transfer.'
    else:
        asunto = f'Transfer confirmed: {transfer.asset.name}'
        resultado = f'The transfer was confirmed. The computer stays with {_employee_name(nuevo)}.'
    nota = f'\nNote from the administrator: {transfer.resolution_note}\n' if transfer.resolution_note else ''
    for employee in (anterior, nuevo):
        correo = _employee_email(employee)
        if not correo:
            logger.info('Transfer %s: %s has no email.', transfer.pk, _employee_name(employee))
            continue
        mensaje = (
            f'Hello {_employee_name(employee)},\n\n'
            f'An administrator resolved the dispute about the transfer of {_asset_label(transfer.asset)} '
            f'from {_employee_name(anterior)} to {_employee_name(nuevo)}.\n\n'
            f'{resultado}\n'
            f'{nota}\n'
            f'{_absolute_url(request, "assets:my_assets")}\n'
        )
        _after_commit(asunto, mensaje, [correo])

