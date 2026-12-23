from django.core.exceptions import PermissionDenied

from assets.models import SELF_SCAN_KINDS
from workOrder.models import Employee


def get_employee(user):
    if not user or not user.is_authenticated:
        return None
    return (
        Employee.objects.select_related('Location')
        .filter(user=user, is_active=True)
        .first()
    )


def is_admin(user):
    employee = get_employee(user)
    return bool((employee and (employee.is_superAdmin or employee.is_admin)) or (user and user.is_staff))


def is_manager(user):
    employee = get_employee(user)
    return bool(employee and employee.is_manager)


def is_supervisor(user):
    employee = get_employee(user)
    return bool(employee and employee.is_supervisor)


def is_read_only(user):
    employee = get_employee(user)
    return bool(employee and employee.is_read_only)


def can_view_cost(user):
    employee = get_employee(user)
    return bool(
        employee
        and is_admin(user)
        and not employee.is_read_only
        and employee.is_asset_cost_manager
    )


def can_grant_cost(user):
    employee = get_employee(user)
    return bool(
        employee
        and can_manage_assets(user)
        and (employee.is_superAdmin or employee.is_asset_cost_manager)
    )


def can_manage_catalog(user):
    return is_admin(user) and not is_read_only(user)


def can_manage_assets(user):
    return is_admin(user) and not is_read_only(user)


def can_assign_assets(user):
    return (is_admin(user) or is_manager(user)) and not is_read_only(user)


def can_view_assets(user):
    employee = get_employee(user)
    return bool(is_admin(user) or is_manager(user) or is_supervisor(user) or employee)


def can_view_reports(user):
    return bool(is_admin(user) or is_manager(user) or is_supervisor(user))


def can_view_software(user, asset):
    if is_admin(user):
        return True
    employee = get_employee(user)
    return bool(
        employee
        and asset.assignments.filter(employee=employee, returned_at__isnull=True).exists()
    )


def can_access_location(user, location):
    if is_admin(user):
        return True
    employee = get_employee(user)
    return bool(
        employee
        and employee.Location_id
        and location
        and employee.Location_id == location.pk
    )


def require_admin(user):
    if not can_manage_assets(user):
        raise PermissionDenied('You do not have permission to manage asset inventory.')


def require_assignment_permission(user):
    if not can_assign_assets(user):
        raise PermissionDenied('You do not have permission to assign assets.')


def require_location_permission(user, location):
    if not can_access_location(user, location):
        raise PermissionDenied('You can only operate within your assigned location.')


def can_view_consumables(user):
    return bool(is_admin(user) or is_manager(user) or is_supervisor(user))


def can_operate_consumables(user):
    return bool((is_admin(user) or is_manager(user)) and not is_read_only(user))


def can_self_scan(employee, assignment):
    asset = assignment.asset
    return bool(
        employee
        and assignment.employee_id == employee.pk
        and assignment.returned_at is None
        and asset.status == 'assigned'
        and asset.category.kind in SELF_SCAN_KINDS
    )


def can_configure_inventory_code(user):
    employee = get_employee(user)
    return bool(employee and employee.is_superAdmin and not employee.is_read_only)


def can_assign_inventory_code(user, asset):
    if can_manage_assets(user):
        return True
    employee = get_employee(user)
    return bool(
        employee
        and employee.is_manager
        and not employee.is_read_only
        and employee.Location_id
        and asset.assignments.filter(
            returned_at__isnull=True,
            location_id=employee.Location_id,
        ).exists()
    )
