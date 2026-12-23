from datetime import datetime, timedelta
from decimal import Decimal

from django.db.models import DecimalField, Exists, F, OuterRef, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.dateparse import parse_date

from workOrder.models import Employee, Locations, employeeLocation, workOrder

from assets import permissions
from assets.models import (
    COMPUTER_TECHNICAL_FIELDS,
    TRANSFER_DISPUTE_DAYS,
    CaptureTicket,
    Asset,
    AssetAssignment,
    AssetAuditLog,
    AssetCategory,
    AssetTransfer,
    AssetVersion,
    CaptureDevice,
    ComputerAssetDetail,
    ComputerSoftware,
    ConsumableLot,
    ConsumableMaterial,
    ConsumableMovement,
    Provider,
    Warehouse,
    WarehouseMovement,
)


def parse_termination_date(value):
    if not value:
        return None
    parsed = parse_date(str(value).strip())
    if parsed:
        return parsed
    for fmt in ('%m/%d/%Y', '%d/%m/%Y', '%m-%d-%Y', '%d-%m-%Y'):
        try:
            return datetime.strptime(str(value).strip(), fmt).date()
        except ValueError:
            continue
    return None


def format_termination_date(value):
    parsed = parse_termination_date(value)
    return parsed.isoformat() if parsed else 'No valid date'


def asset_queryset(user, include_cost=None):
    queryset = Asset.objects.select_related('category', 'current_warehouse')
    if include_cost is None:
        include_cost = permissions.can_view_cost(user)
    if not include_cost:
        queryset = queryset.defer(
            'acquisition_cost',
            'replacement_cost',
            'supplier',
            'purchase_date',
            'cost_updated_at',
            'cost_updated_by',
        )
    return queryset


def _visible_asset_queryset(user):
    queryset = asset_queryset(user)
    if permissions.is_admin(user):
        return queryset
    employee = permissions.get_employee(user)
    if not employee:
        return queryset.none()
    if permissions.is_manager(user) or permissions.is_supervisor(user):
        return queryset.filter(
            Q(
                assignments__returned_at__isnull=True,
                assignments__location=employee.Location,
            )
            | Q(status='available', current_warehouse__is_central=True)
        ).distinct()
    return queryset.filter(
        assignments__employee=employee,
        assignments__returned_at__isnull=True,
    ).distinct()


def report_asset_queryset(user):
    return _visible_asset_queryset(user)


DISCONTINUED_OR_RETIRED = 'discontinued_retired'
DISCONTINUED_OR_RETIRED_STATUSES = ('discontinued', 'retired')


def asset_list_for_user(
    user,
    category=None,
    status=None,
    warehouse=None,
    search=None,
    needs_review=None,
    scan_alerts=False,
    pending_location=False,
):
    queryset = _visible_asset_queryset(user)
    queryset = queryset.annotate(
        has_pending_location=Exists(
            AssetAssignment.objects.filter(
                asset=OuterRef('pk'),
                returned_at__isnull=True,
                location__isnull=True,
            )
        )
    )
    if pending_location:
        queryset = queryset.filter(has_pending_location=True)
    if scan_alerts:
        queryset = _scan_alerts(queryset)
    else:
        queryset = queryset.annotate(has_open_dispute=Exists(_open_disputes()))
    if needs_review:
        queryset = _pending_review(queryset)
    elif needs_review is not None:
        queryset = queryset.filter(needs_review=False)
    if category:
        queryset = queryset.filter(category_id=category)
    if status == DISCONTINUED_OR_RETIRED:
        queryset = queryset.filter(status__in=DISCONTINUED_OR_RETIRED_STATUSES)
    elif status:
        queryset = queryset.filter(status=status)
    if warehouse:
        queryset = queryset.filter(current_warehouse_id=warehouse)
    if search:
        queryset = queryset.filter(
            Q(name__icontains=search)
            | Q(brand__icontains=search)
            | Q(model__icontains=search)
            | Q(serial_number__icontains=search)
            | Q(inventory_number__icontains=search)
        )
    return queryset.order_by('name', 'id')



def _pending_review(queryset):
    return queryset.filter(needs_review=True, is_active=True).exclude(status__in=('retired', 'discontinued'))


def _pending_location(queryset):
    return queryset.filter(
        Exists(
            AssetAssignment.objects.filter(
                asset=OuterRef('pk'),
                returned_at__isnull=True,
                location__isnull=True,
            )
        )
    )


def pending_location_count(user):
    if not permissions.is_admin(user):
        return 0
    return _pending_location(_visible_asset_queryset(user)).count()


def _open_disputes():
    return AssetTransfer.objects.filter(asset=OuterRef('pk'), status='disputed')


def _scan_alerts(queryset):
    return queryset.annotate(has_open_dispute=Exists(_open_disputes())).filter(
        Q(scan_alert__gt='') | Q(has_open_dispute=True)
    )


def scan_alert_count(user):
    return _scan_alerts(_visible_asset_queryset(user)).count()


def open_dispute_for_asset(asset):
    return AssetTransfer.objects.select_related(
        'from_assignment__employee',
        'to_assignment__employee',
    ).filter(asset=asset, status='disputed').order_by('-disputed_at', '-id').first()


def transfer_for_resolution(transfer_id):
    transfer = AssetTransfer.objects.select_related(
        'asset__category',
        'from_assignment__employee',
        'from_assignment__location',
        'to_assignment__employee',
        'to_assignment__location',
        'disputed_by',
        'resolved_by',
    ).filter(pk=transfer_id).first()
    if transfer:
        transfer.from_name = _employee_name(transfer.from_assignment.employee)
        transfer.to_name = _employee_name(transfer.to_assignment.employee)
        transfer.changed_hands = not AssetAssignment.objects.filter(
            pk=transfer.to_assignment_id,
            returned_at__isnull=True,
        ).exists()
    return transfer


def pending_review_count(user):
    return _pending_review(_visible_asset_queryset(user)).count()

def can_view_asset(user, asset):
    if permissions.is_admin(user):
        return True
    employee = permissions.get_employee(user)
    if not employee:
        return False
    if permissions.is_manager(user) or permissions.is_supervisor(user):
        return bool(
            asset.assignments.filter(
                returned_at__isnull=True,
                location=employee.Location,
            ).exists()
            or (
                asset.status == 'available'
                and asset.current_warehouse
                and asset.current_warehouse.is_central
            )
        )
    return asset.assignments.filter(employee=employee).exists()


def asset_detail_for_user(user, asset_id):
    asset = (
        asset_queryset(user)
        .select_related('computer_detail', 'vehicle_detail', 'uniform_detail')
        .filter(pk=asset_id)
        .first()
    )
    if not asset or not can_view_asset(user, asset):
        return None
    return asset


def category_list(include_inactive=False):
    queryset = AssetCategory.objects.all()
    if not include_inactive:
        queryset = queryset.filter(is_active=True)
    return queryset.order_by('name')


def warehouse_list(include_inactive=False):
    queryset = Warehouse.objects.select_related('parent')
    if not include_inactive:
        queryset = queryset.filter(is_active=True)
    return queryset.order_by('name')


def assignment_list_for_user(user, scope='active'):
    queryset = AssetAssignment.objects.select_related(
        'asset',
        'asset__category',
        'employee',
        'location',
        'assigned_by',
        'returned_by',
    )
    if permissions.is_admin(user):
        pass
    else:
        employee = permissions.get_employee(user)
        if not employee:
            return queryset.none()
        if permissions.is_manager(user) or permissions.is_supervisor(user):
            queryset = queryset.filter(location=employee.Location)
        else:
            queryset = queryset.filter(employee=employee)
    if scope == 'active':
        queryset = queryset.filter(returned_at__isnull=True)
    elif scope == 'history':
        queryset = queryset.filter(returned_at__isnull=False)
    elif scope == 'pending':
        queryset = queryset.filter(
            returned_at__isnull=True,
            employee__is_active=False,
        )
    return queryset.order_by('-assigned_at', '-id')


def assignments_for_asset(asset):
    return asset.assignments.select_related(
        'employee',
        'location',
        'assigned_by',
        'returned_by',
    ).order_by('-assigned_at', '-id')


def active_assignment_for_asset(asset):
    return asset.assignments.select_related('employee', 'location').filter(
        returned_at__isnull=True,
    ).first()


def available_assets_for_assignment(user):
    queryset = asset_queryset(user).filter(status='available', is_active=True)
    if permissions.is_admin(user):
        return queryset.order_by('name', 'id')
    employee = permissions.get_employee(user)
    if not employee or not permissions.is_manager(user):
        return queryset.none()
    return queryset.filter(current_warehouse__is_central=True).order_by('name', 'id')


def my_assignments(employee, include_history=True):
    if not employee:
        return AssetAssignment.objects.none()
    queryset = AssetAssignment.objects.select_related(
        'asset',
        'asset__category',
        'asset__current_warehouse',
        'location',
    ).filter(employee=employee)
    if not include_history:
        queryset = queryset.filter(returned_at__isnull=True)
    return queryset.order_by('-assigned_at', '-id')


def pending_return_assignments(user):
    return assignment_list_for_user(user, scope='pending')


def dashboard_pending_returns(user, limit=10):
    today = timezone.localdate()
    assignments = list(pending_return_assignments(user))
    for assignment in assignments:
        terminated = parse_termination_date(assignment.employee.termination_date)
        assignment.termination_date_display = terminated.isoformat() if terminated else 'No valid date'
        assignment.days_since_termination = (today - terminated).days if terminated else None
    assignments.sort(
        key=lambda item: (item.days_since_termination is None, -(item.days_since_termination or 0))
    )
    return assignments[:limit]


def dashboard_scope_label(user):
    if permissions.is_admin(user):
        return 'Showing all locations.'
    employee = permissions.get_employee(user)
    if employee and (permissions.is_manager(user) or permissions.is_supervisor(user)):
        location = employee.Location.name if employee.Location else 'your location'
        return f'Showing {location} and available stock in central warehouses.'
    return 'Showing your active assignments.'


def asset_movements(asset):
    return WarehouseMovement.objects.select_related(
        'from_warehouse',
        'to_warehouse',
        'created_by',
    ).filter(asset=asset).order_by('-created_at', '-id')


def asset_audit_logs(asset, limit=50):
    return AssetAuditLog.objects.select_related('user', 'capture_device').filter(
        entity_type='asset',
        entity_id=str(asset.pk),
    ).order_by('-created_at', '-id')[:limit]


def employees_for_location(location):
    linked = employeeLocation.objects.filter(LocationID=location).values('employeeID')
    return Employee.objects.filter(
        Q(Location=location) | Q(pk__in=linked),
        is_active=True,
    ).order_by('first_name', 'last_name')


def filter_employees_and_locations(user):
    employees = Employee.objects.filter(is_active=True).select_related('Location')
    locations = Locations.objects.filter(is_active=True)
    if not permissions.is_admin(user):
        employee = permissions.get_employee(user)
        location = employee.Location if employee else None
        if location:
            employees = employees_for_location(location).select_related('Location')
            locations = locations.filter(pk=location.pk)
        else:
            employees = employees.none()
            locations = locations.none()
    return employees.order_by('first_name', 'last_name'), locations.order_by('name')


def cost_manager_employees(search=None):
    queryset = Employee.objects.select_related('Location', 'user').filter(
        Q(is_admin=True) | Q(is_superAdmin=True),
        is_active=True,
        is_read_only=False,
    )
    for term in (search or '').split():
        queryset = queryset.filter(
            Q(first_name__icontains=term)
            | Q(last_name__icontains=term)
            | Q(user__username__icontains=term)
            | Q(Location__name__icontains=term)
        )
    return queryset.order_by('first_name', 'last_name', 'pk')


def dashboard_counts(user):
    assets = _visible_asset_queryset(user)
    assignments = assignment_list_for_user(user, scope='active')
    pending = assignment_list_for_user(user, scope='pending')
    return {
        'assets_total': assets.count(),
        'assets_available': assets.filter(status='available').count(),
        'assets_assigned': assets.filter(status='assigned').count(),
        'assets_discontinued': assets.filter(
            status__in=DISCONTINUED_OR_RETIRED_STATUSES,
        ).count(),
        'assignments_active': assignments.count(),
        'assignments_pending_return': pending.count(),
    }


def computer_detail_for_asset(asset):
    return ComputerAssetDetail.objects.select_related('updated_by').filter(asset=asset).first()


def software_for_asset(user, asset, search=None):
    if not permissions.can_view_software(user, asset):
        return ComputerSoftware.objects.none()
    queryset = ComputerSoftware.objects.filter(asset=asset)
    texto = (search or '').strip()
    if texto:
        queryset = queryset.filter(
            Q(name__icontains=texto)
            | Q(version__icontains=texto)
            | Q(publisher__icontains=texto)
        )
    return queryset


def visible_changed_fields(changed_fields, can_view_software):
    cambios = dict(changed_fields or {})
    if not can_view_software:
        cambios.pop('software', None)
    return cambios


def asset_versions(asset, limit=None):
    queryset = AssetVersion.objects.select_related('created_by').filter(asset=asset).order_by(
        '-version_number',
        '-id',
    )
    return queryset[:limit] if limit else queryset


def capture_devices_for_user(user):
    return CaptureDevice.objects.filter(user=user).order_by('-created_at', '-id')


def capture_devices():
    return CaptureDevice.objects.select_related('user', 'created_by').order_by(
        '-created_at',
        '-id',
    )


def uniform_asset_list_for_user(user, status=None, search=None):
    queryset = _visible_asset_queryset(user).filter(category__kind='uniform')
    if status:
        queryset = queryset.filter(status=status)
    if search:
        queryset = queryset.filter(
            Q(name__icontains=search)
            | Q(uniform_detail__uniform_code__icontains=search)
            | Q(uniform_detail__garment_type__icontains=search)
            | Q(uniform_detail__lot_code__icontains=search)
        )
    return queryset.select_related(
        'category',
        'current_warehouse',
        'uniform_detail',
    ).order_by('name', 'id')


def vehicle_asset_list_for_user(user, status=None, search=None, due_days=None):
    queryset = _visible_asset_queryset(user).filter(category__kind='vehicle')
    if status:
        queryset = queryset.filter(status=status)
    if search:
        queryset = queryset.filter(
            Q(name__icontains=search)
            | Q(vehicle_detail__license_plate__icontains=search)
            | Q(vehicle_detail__vin__icontains=search)
            | Q(vehicle_detail__vehicle_type__icontains=search)
        )
    if due_days:
        cutoff = timezone.localdate() + timedelta(days=due_days)
        queryset = queryset.filter(
            Q(vehicle_detail__soat_expiry__lte=cutoff)
            | Q(vehicle_detail__technomechanical_expiry__lte=cutoff)
            | Q(vehicle_detail__insurance_expiry__lte=cutoff)
        )
    return queryset.select_related(
        'category',
        'current_warehouse',
        'vehicle_detail',
    ).order_by('name', 'id')


def vehicle_document_alerts(detail, days=30):
    if not detail:
        return []
    today = timezone.localdate()
    cutoff = today + timedelta(days=days)
    alerts = []
    documents = (
        ('SOAT', detail.soat_expiry),
        ('Technomechanical inspection', detail.technomechanical_expiry),
        ('Insurance', detail.insurance_expiry),
    )
    for label, expiry in documents:
        if not expiry:
            continue
        remaining = (expiry - today).days
        if remaining < 0:
            state = 'expired'
        elif expiry <= cutoff:
            state = 'due'
        else:
            state = 'ok'
        alerts.append(
            {
                'label': label,
                'expiry': expiry,
                'remaining_days': remaining,
                'state': state,
            }
        )
    return alerts


def _consumable_lot_scope(user, queryset):
    if permissions.is_admin(user):
        return queryset
    employee = permissions.get_employee(user)
    if not employee:
        return queryset.none()
    if permissions.is_manager(user) or permissions.is_supervisor(user):
        return queryset.filter(project__Location=employee.Location)
    return queryset.none()


def consumable_lot_queryset(user, include_cost=None):
    queryset = ConsumableLot.objects.select_related(
        'material',
        'warehouse',
        'provider',
        'project',
        'project__Location',
    )
    if include_cost is None:
        include_cost = permissions.can_view_cost(user)
    if not include_cost:
        queryset = queryset.defer('unit_cost')
    return _consumable_lot_scope(user, queryset)


def consumable_lot_list_for_user(
    user,
    material=None,
    warehouse=None,
    provider=None,
    project=None,
    search=None,
    low_stock=False,
    include_inactive=False,
):
    queryset = consumable_lot_queryset(user)
    if not include_inactive:
        queryset = queryset.filter(is_active=True, material__is_active=True)
    if material:
        queryset = queryset.filter(material_id=material)
    if warehouse:
        queryset = queryset.filter(warehouse_id=warehouse)
    if provider:
        queryset = queryset.filter(provider_id=provider)
    if project:
        queryset = queryset.filter(project_id=project)
    if low_stock:
        queryset = queryset.filter(quantity_on_hand__lte=F('material__minimum_stock'))
    if search:
        queryset = queryset.filter(
            Q(material__name__icontains=search)
            | Q(material__code__icontains=search)
            | Q(lot_code__icontains=search)
            | Q(provider__name__icontains=search)
        )
    return queryset.order_by('material__name', 'lot_code', 'id')


def low_stock_consumable_lots(user):
    return consumable_lot_list_for_user(user, low_stock=True)


def consumable_reconciliation_for_user(user, **filters):
    zero = Value(Decimal('0'), output_field=DecimalField(max_digits=14, decimal_places=2))
    return consumable_lot_list_for_user(user, **filters).annotate(
        received_total=Coalesce(
            Sum(
                'movements__quantity',
                filter=Q(movements__movement_type='receipt'),
            ),
            zero,
        ),
        consumed_total=Coalesce(
            Sum(
                'movements__quantity',
                filter=Q(movements__movement_type='consumption'),
            ),
            zero,
        ),
        returned_total=Coalesce(
            Sum(
                'movements__quantity',
                filter=Q(movements__movement_type='return'),
            ),
            zero,
        ),
        adjustment_increase_total=Coalesce(
            Sum(
                'movements__quantity',
                filter=Q(
                    movements__movement_type='adjustment',
                    movements__direction='increase',
                ),
            ),
            zero,
        ),
        adjustment_decrease_total=Coalesce(
            Sum(
                'movements__quantity',
                filter=Q(
                    movements__movement_type='adjustment',
                    movements__direction='decrease',
                ),
            ),
            zero,
        ),
    )


def provider_list(include_inactive=False):
    queryset = Provider.objects.all()
    if not include_inactive:
        queryset = queryset.filter(is_active=True)
    return queryset.order_by('name', 'id')


def consumable_material_list(include_inactive=False):
    queryset = ConsumableMaterial.objects.all()
    if not include_inactive:
        queryset = queryset.filter(is_active=True)
    return queryset.order_by('name', 'id')


def consumable_movements_for_lot(lot):
    return ConsumableMovement.objects.select_related(
        'employee',
        'project',
        'provider',
        'created_by',
    ).filter(lot=lot).order_by('-movement_date', '-created_at', '-id')


def consumable_movement_list_for_user(
    user,
    movement_type=None,
    material=None,
    project=None,
    date_from=None,
    date_to=None,
):
    queryset = ConsumableMovement.objects.select_related(
        'material',
        'lot',
        'lot__warehouse',
        'employee',
        'project',
        'project__Location',
        'provider',
        'created_by',
    )
    if permissions.is_admin(user):
        pass
    else:
        employee = permissions.get_employee(user)
        if not employee:
            return queryset.none()
        if permissions.is_manager(user) or permissions.is_supervisor(user):
            queryset = queryset.filter(lot__project__Location=employee.Location)
        else:
            return queryset.none()
    if movement_type:
        queryset = queryset.filter(movement_type=movement_type)
    if material:
        queryset = queryset.filter(material_id=material)
    if project:
        queryset = queryset.filter(project_id=project)
    if date_from:
        queryset = queryset.filter(movement_date__gte=date_from)
    if date_to:
        queryset = queryset.filter(movement_date__lte=date_to)
    return queryset.order_by('-movement_date', '-created_at', '-id')


SCAN_STATUS_MESSAGES = {
    'pending': 'Run the downloaded file on this computer.',
    'captured': 'The technical sheet of this computer was updated.',
    'expired': 'The scan link expired before the scan ran. Request a new scan.',
    'superseded': 'This scan request was replaced by a newer one.',
    'cancelled': 'Scan cancelled. You can request a new scan.',
}


REGISTER_SCAN_MESSAGES = {
    'registered': 'This computer was registered and assigned to you. An administrator will add its inventory number.',
    'assigned': 'This computer was assigned to you.',
    'updated': 'This computer is already assigned to you. Its technical sheet was updated.',
    'transferred': f'This computer was transferred to you. The previous holder can dispute it for {TRANSFER_DISPUTE_DAYS} days.',
}

TRANSFER_EXPIRED_MESSAGE = 'The transfer confirmation expired. Scan the computer again.'


SCAN_HINTS = {
    'serial_mismatch': 'Run the scan on your assigned computer or ask an administrator to check the registered serial number.',
    'serial_generic': 'Ask an administrator to check this computer.',
}


def latest_scan_tickets(user, asset_ids):
    tickets = {}
    queryset = CaptureTicket.objects.filter(
        user=user,
        purpose='self_scan',
        asset_id__in=list(asset_ids),
    ).order_by(
        'asset_id', '-created_at', '-id'
    )
    for ticket in queryset:
        tickets.setdefault(ticket.asset_id, ticket)
    return tickets


def _employee_name(employee):
    return f'{employee.first_name} {employee.last_name}'.strip()


def scan_ticket_status(ticket, now=None):
    now = now or timezone.now()
    status = ticket.result
    if status == 'pending' and ticket.used_at is None and ticket.expires_at <= now:
        status = 'expired'
    if status == 'awaiting_confirmation' and ticket.expires_at <= now:
        status = 'expired'
    waiting = status in ('pending', 'awaiting_confirmation')
    register = ticket.purpose == 'register'
    updated_fields = []
    if status == 'captured':
        log = ticket.audit_logs.filter(action='self_capture').order_by('-id').first()
        if log:
            updated_fields = [
                field
                for field in COMPUTER_TECHNICAL_FIELDS
                if (log.before or {}).get(field) != (log.after or {}).get(field)
            ]
    serials = None
    if status == 'rejected' and ticket.result_code in SCAN_HINTS:
        log = ticket.audit_logs.filter(action='denied').order_by('-id').first()
        serials = (log.after or {}).get('serials') if log else None
    holder = None
    if status == 'awaiting_confirmation' and ticket.assignment_id:
        holder = _employee_name(ticket.assignment.employee)
    if holder:
        message = f'This computer is assigned to {holder}. Confirm to transfer it to you.'
    elif status == 'expired' and ticket.result == 'awaiting_confirmation':
        message = TRANSFER_EXPIRED_MESSAGE
    elif status in ('rejected', 'expired') and ticket.result_detail:
        message = ticket.result_detail
    elif status == 'captured' and register and ticket.result_code in REGISTER_SCAN_MESSAGES:
        message = REGISTER_SCAN_MESSAGES[ticket.result_code]
    else:
        message = SCAN_STATUS_MESSAGES.get(status, '')
    return {
        'ticket_id': ticket.pk,
        'purpose': ticket.purpose,
        'asset_id': ticket.asset_id,
        'asset_name': ticket.asset.name if register and ticket.asset_id else None,
        'status': status,
        'outcome': ticket.result_code if register and status == 'captured' else None,
        'error_code': ticket.result_code if status != 'captured' else None,
        'message': message,
        'current_holder': holder,
        'serials': serials,
        'hint': SCAN_HINTS.get(ticket.result_code) if serials else None,
        'updated_fields': updated_fields,
        'expires_at': ticket.expires_at.isoformat(),
        'seconds_left': max(0, int((ticket.expires_at - now).total_seconds())) if waiting else 0,
        'finished': not waiting,
    }


def open_register_ticket(user, now=None):
    now = now or timezone.now()
    return CaptureTicket.objects.select_related('assignment__employee').filter(
        user=user,
        purpose='register',
        result__in=('pending', 'awaiting_confirmation'),
        expires_at__gt=now,
    ).order_by('-created_at', '-id').first()


def transfers_from_employee(employee, now=None):
    if not employee:
        return []
    now = now or timezone.now()
    queryset = AssetTransfer.objects.select_related(
        'asset',
        'to_assignment__employee',
    ).filter(
        from_assignment__employee=employee,
        transferred_at__gt=now - timedelta(days=TRANSFER_DISPUTE_DAYS),
    ).order_by('-transferred_at', '-id')
    return [
        {
            'transfer': transfer,
            'to_name': _employee_name(transfer.to_assignment.employee),
            'can_dispute': transfer.can_be_disputed(now),
            'deadline': transfer.dispute_deadline(),
        }
        for transfer in queryset
    ]


def search_work_orders(query, location=None, limit=20):
    query = (query or '').strip()
    if len(query) < 2:
        return []
    orders = workOrder.objects.select_related('Location').filter(
        Q(workOrderId__icontains=query) | Q(prismID__icontains=query) | Q(PO__icontains=query)
    )
    if location is not None:
        orders = orders.filter(Location=location)
    return list(orders.order_by('workOrderId', 'id')[:limit])
