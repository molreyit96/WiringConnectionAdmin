import hashlib
import secrets
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Max, Q, Sum
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from workOrder.models import Employee, Locations, employeeLocation

from assets import notifications, permissions, selectors
from assets.models import (
    COMPUTER_DEVICE_TYPE_CHOICES,
    COMPUTER_TECHNICAL_FIELDS,
    SELF_SCAN_KINDS,
    TRANSFER_DISPUTE_DAYS,
    Asset,
    AssetAssignment,
    AssetAuditLog,
    AssetCategory,
    AssetPhoto,
    AssetTransfer,
    AssetVersion,
    CaptureDevice,
    CaptureTicket,
    ComputerAssetDetail,
    ComputerSoftware,
    ConsumableLot,
    ConsumableMaterial,
    ConsumableMovement,
    InventoryCodeSettings,
    Provider,
    UniformDetail,
    VehicleDetail,
    Warehouse,
    WarehouseMovement,
)


class AssetServiceError(Exception):
    pass


class AssetValidationError(AssetServiceError):
    pass


class AssetPermissionDenied(AssetServiceError):
    pass


def _json_safe(value):
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if hasattr(value, 'pk'):
        return value.pk
    return value


def _request_meta(request):
    if not request:
        return {}
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    ip_address = forwarded.split(',')[0].strip() if forwarded else request.META.get('REMOTE_ADDR')
    return {
        'ip_address': ip_address or None,
        'user_agent': (request.META.get('HTTP_USER_AGENT') or '')[:300] or None,
    }


def write_audit(
    entity_type,
    entity_id,
    action,
    user=None,
    before=None,
    after=None,
    reason=None,
    request=None,
    capture_device=None,
    capture_ticket=None,
):
    meta = _request_meta(request)
    return AssetAuditLog.objects.create(
        entity_type=entity_type,
        entity_id=str(entity_id),
        action=action,
        before=_json_safe(before or {}),
        after=_json_safe(after or {}),
        reason=reason,
        user=user if getattr(user, 'is_authenticated', False) else None,
        capture_device=capture_device,
        capture_ticket=capture_ticket,
        ip_address=meta.get('ip_address'),
        user_agent=meta.get('user_agent'),
    )


def _deny(user, entity_type, entity_id, action, reason, request=None, before=None, after=None):
    write_audit(
        entity_type=entity_type,
        entity_id=entity_id,
        action='denied',
        user=user,
        before=before,
        after=after,
        reason=reason,
        request=request,
    )
    raise AssetPermissionDenied(reason)


def _assert_manage_assets(user, request=None, entity_type='asset', entity_id=''):
    if not permissions.can_manage_assets(user):
        _deny(
            user,
            entity_type,
            entity_id or 'permission',
            'denied',
            'You do not have permission to manage asset inventory.',
            request=request,
        )


def _assert_assign_assets(user, request=None, entity_type='assignment', entity_id=''):
    if not permissions.can_assign_assets(user):
        _deny(
            user,
            entity_type,
            entity_id or 'permission',
            'denied',
            'You do not have permission to assign assets.',
            request=request,
        )


def _clean(instance):
    try:
        instance.full_clean()
    except DjangoValidationError as exc:
        raise AssetValidationError('; '.join(exc.messages))


def _category_snapshot(category):
    return {
        'code': category.code,
        'name': category.name,
        'kind': category.kind,
        'requires_serial': category.requires_serial,
        'requires_inventory_number': category.requires_inventory_number,
        'is_active': category.is_active,
    }


def _warehouse_snapshot(warehouse):
    return {
        'code': warehouse.code,
        'name': warehouse.name,
        'warehouse_type': warehouse.warehouse_type,
        'parent_id': warehouse.parent_id,
        'is_central': warehouse.is_central,
        'is_active': warehouse.is_active,
    }


def _asset_snapshot(asset):
    snapshot = {
        'category_id': asset.category_id,
        'category_code': asset.category.code,
        'name': asset.name,
        'description': asset.description,
        'brand': asset.brand,
        'model': asset.model,
        'serial_number': asset.serial_number,
        'inventory_number': asset.inventory_number,
        'status': asset.status,
        'current_warehouse_id': asset.current_warehouse_id,
        'is_active': asset.is_active,
        'needs_review': asset.needs_review,
        'scan_alert': asset.scan_alert,
    }
    detail = ComputerAssetDetail.objects.filter(asset=asset).first()
    if detail:
        snapshot['computer_detail'] = _computer_detail_snapshot(detail)
    uniform_detail = UniformDetail.objects.filter(asset=asset).first()
    if uniform_detail:
        snapshot['uniform_detail'] = _uniform_detail_snapshot(uniform_detail)
    vehicle_detail = VehicleDetail.objects.filter(asset=asset).first()
    if vehicle_detail:
        snapshot['vehicle_detail'] = _vehicle_detail_snapshot(vehicle_detail)
    return snapshot


def _assignment_snapshot(assignment):
    return {
        'asset_id': assignment.asset_id,
        'employee_id': assignment.employee_id,
        'location_id': assignment.location_id,
        'assigned_at': assignment.assigned_at,
        'returned_at': assignment.returned_at,
        'return_reason': assignment.return_reason,
        'final_status': assignment.final_status,
    }


def _validate_category(category):
    if not category or not category.is_active:
        raise AssetValidationError('Select an active asset category.')


def _validate_warehouse(warehouse):
    if not warehouse or not warehouse.is_active:
        raise AssetValidationError('Select an active warehouse.')


def _validate_movement_destination(destination, movement_type):
    if movement_type not in ('transfer', 'return', 'discontinuation', 'retirement'):
        raise AssetValidationError('Invalid warehouse movement type.')
    if movement_type in ('discontinuation', 'retirement'):
        if destination.warehouse_type != 'discontinued':
            raise AssetValidationError(
                'Discontinued or retired assets must be moved to a discontinued warehouse.'
            )
    elif destination.warehouse_type == 'discontinued':
        raise AssetValidationError(
            'Only discontinued or retired assets can be moved to a discontinued warehouse.'
        )


def _validate_return_status_destination(final_status, destination):
    if final_status in ('discontinued', 'retired'):
        if destination.warehouse_type != 'discontinued':
            raise AssetValidationError(
                'Discontinued or retired assets must be moved to a discontinued warehouse.'
            )
    elif destination.warehouse_type == 'discontinued':
        raise AssetValidationError(
            'Only discontinued or retired assets can be moved to a discontinued warehouse.'
        )


def _validate_chronology(assigned_at, returned_at):
    if assigned_at and returned_at and returned_at < assigned_at:
        raise AssetValidationError('Return date cannot be before assignment date.')


def _employee_can_use_location(employee, location):
    if not employee or not location:
        return False
    if employee.Location_id == location.pk:
        return True
    return employeeLocation.objects.filter(
        employeeID=employee,
        LocationID=location,
    ).exists()


def _validate_employee_location(employee, location):
    if not _employee_can_use_location(employee, location):
        raise AssetValidationError(
            'The selected location is not available for this employee.'
        )


def _validate_required_identifiers(category, serial_number, inventory_number):
    if category.requires_serial and not (serial_number or '').strip():
        raise AssetValidationError('Serial number is required for this category.')
    if category.requires_inventory_number and not (inventory_number or '').strip():
        raise AssetValidationError('Inventory number is required for this category.')


def _next_version_number(asset):
    current = asset.versions.aggregate(max_number=Max('version_number'))['max_number']
    return (current or 0) + 1


def _create_version(asset, user, source='manual', changed_fields=None):
    version = AssetVersion.objects.create(
        asset=asset,
        version_number=_next_version_number(asset),
        snapshot=_json_safe(_asset_snapshot(asset)),
        changed_fields=_json_safe(changed_fields or {}),
        source=source,
        created_by=user if getattr(user, 'is_authenticated', False) else None,
    )
    return version


def _create_movement(
    asset,
    user,
    movement_type,
    reason,
    from_warehouse=None,
    to_warehouse=None,
    notes=None,
):
    return WarehouseMovement.objects.create(
        asset=asset,
        from_warehouse=from_warehouse,
        to_warehouse=to_warehouse,
        movement_type=movement_type,
        reason=reason,
        notes=notes,
        created_by=user if getattr(user, 'is_authenticated', False) else None,
    )


def _handle_integrity_error(exc, message):
    if isinstance(exc, IntegrityError):
        raise AssetValidationError(message)
    raise exc


def create_category(user, data, request=None):
    _assert_manage_assets(user, request=request, entity_type='asset', entity_id='category')
    category = AssetCategory(**data)
    _clean(category)
    try:
        with transaction.atomic():
            category.save()
            write_audit(
                entity_type='asset',
                entity_id=category.pk,
                action='create',
                user=user,
                after=_category_snapshot(category),
                reason='Asset category created',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'Category code must be unique.')
    return category


def update_category(user, category, data, request=None):
    _assert_manage_assets(user, request=request, entity_type='asset', entity_id=category.pk)
    before = _category_snapshot(category)
    for field in (
        'code',
        'name',
        'kind',
        'description',
        'requires_serial',
        'requires_inventory_number',
        'requires_technical_sheet',
        'is_active',
    ):
        if field in data:
            setattr(category, field, data[field])
    _clean(category)
    try:
        with transaction.atomic():
            category.save()
            write_audit(
                entity_type='asset',
                entity_id=category.pk,
                action='update',
                user=user,
                before=before,
                after=_category_snapshot(category),
                reason='Asset category updated',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'Category code must be unique.')
    return category


def toggle_category(user, category, request=None):
    return update_category(user, category, {'is_active': not category.is_active}, request=request)


def create_warehouse(user, data, request=None):
    _assert_manage_assets(user, request=request, entity_type='warehouse', entity_id='new')
    warehouse = Warehouse(**data)
    _clean(warehouse)
    try:
        with transaction.atomic():
            warehouse.save()
            write_audit(
                entity_type='warehouse',
                entity_id=warehouse.pk,
                action='create',
                user=user,
                after=_warehouse_snapshot(warehouse),
                reason='Warehouse created',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'Warehouse code must be unique and only one central warehouse can be active.')
    return warehouse


def update_warehouse(user, warehouse, data, request=None):
    _assert_manage_assets(user, request=request, entity_type='warehouse', entity_id=warehouse.pk)
    before = _warehouse_snapshot(warehouse)
    parent = data.get('parent')
    if parent and parent.pk == warehouse.pk:
        raise AssetValidationError('A warehouse cannot be its own parent.')
    if data.get('is_active') is False and warehouse.is_active:
        if warehouse.asset_set.filter(is_active=True).exists():
            raise AssetValidationError('Move or retire active assets before deactivating this warehouse.')
    for field in (
        'code',
        'name',
        'warehouse_type',
        'parent',
        'is_central',
        'address',
        'is_active',
    ):
        if field in data:
            setattr(warehouse, field, data[field])
    _clean(warehouse)
    try:
        with transaction.atomic():
            warehouse.save()
            write_audit(
                entity_type='warehouse',
                entity_id=warehouse.pk,
                action='update',
                user=user,
                before=before,
                after=_warehouse_snapshot(warehouse),
                reason='Warehouse updated',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'Warehouse code must be unique and only one central warehouse can be active.')
    return warehouse


def toggle_warehouse(user, warehouse, request=None):
    return update_warehouse(user, warehouse, {'is_active': not warehouse.is_active}, request=request)


def create_asset(user, data, request=None):
    _assert_manage_assets(user, request=request, entity_type='asset', entity_id='new')
    category = data.get('category')
    current_warehouse = data.get('current_warehouse')
    _validate_category(category)
    _validate_warehouse(current_warehouse)
    if not current_warehouse.is_central:
        raise AssetValidationError('New assets must be placed in the central warehouse.')
    _validate_required_identifiers(
        category,
        data.get('serial_number'),
        data.get('inventory_number'),
    )
    cost_fields = ('acquisition_cost', 'purchase_date', 'supplier', 'replacement_cost')
    if any(data.get(field) not in (None, '') for field in cost_fields) and not permissions.can_view_cost(user):
        _deny(
            user,
            'cost',
            'new',
            'cost_change',
            'You do not have permission to set asset costs.',
            request=request,
        )

    asset = Asset(
        category=category,
        name=data.get('name', '').strip(),
        description=data.get('description'),
        brand=data.get('brand'),
        model=data.get('model'),
        serial_number=(data.get('serial_number') or '').strip(),
        inventory_number=(data.get('inventory_number') or '').strip(),
        status='available',
        current_warehouse=current_warehouse,
        acquisition_cost=data.get('acquisition_cost'),
        purchase_date=data.get('purchase_date'),
        supplier=data.get('supplier'),
        replacement_cost=data.get('replacement_cost'),
        created_by=user if getattr(user, 'is_authenticated', False) else None,
        updated_by=user if getattr(user, 'is_authenticated', False) else None,
    )
    if asset.acquisition_cost is not None or asset.replacement_cost is not None:
        asset.cost_updated_at = timezone.now()
        asset.cost_updated_by = user if getattr(user, 'is_authenticated', False) else None
    _clean(asset)
    try:
        with transaction.atomic():
            asset.save()
            if category.kind in ('computer', 'tablet'):
                ComputerAssetDetail.objects.create(
                    asset=asset,
                    capture_source='manual',
                    updated_by=user if getattr(user, 'is_authenticated', False) else None,
                )
            _create_movement(
                asset=asset,
                user=user,
                movement_type='entry',
                reason='Initial entry',
                to_warehouse=current_warehouse,
            )
            _create_version(asset, user, source='manual', changed_fields={'created': True})
            write_audit(
                entity_type='asset',
                entity_id=asset.pk,
                action='create',
                user=user,
                after=_asset_snapshot(asset),
                reason='Asset created',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'Serial number and inventory number must be unique.')
    return asset


def update_asset(user, asset, data, request=None):
    before = _asset_snapshot(asset)
    _assert_manage_assets(user, request=request, entity_type='asset', entity_id=asset.pk)
    cost_fields = ('acquisition_cost', 'purchase_date', 'supplier', 'replacement_cost')
    cost_changed = any(
        field in data and data.get(field) != getattr(asset, field)
        for field in cost_fields
    )
    if cost_changed and not permissions.can_view_cost(user):
        _deny(
            user,
            'cost',
            asset.pk,
            'cost_change',
            'You do not have permission to change asset costs.',
            request=request,
            before=before,
        )

    category = data.get('category', asset.category)
    current_warehouse = data.get('current_warehouse', asset.current_warehouse)
    _validate_category(category)
    _validate_warehouse(current_warehouse)
    serial_number = data.get('serial_number', asset.serial_number)
    inventory_number = data.get('inventory_number', asset.inventory_number)
    _validate_required_identifiers(category, serial_number, inventory_number)

    original_warehouse = asset.current_warehouse
    warehouse_changed = current_warehouse.pk != original_warehouse.pk
    if warehouse_changed:
        if asset.assignments.filter(returned_at__isnull=True).exists():
            raise AssetValidationError(
                'Return or reassign the active assignment before changing the warehouse.'
            )
        _validate_movement_destination(current_warehouse, 'transfer')
    for field in (
        'category',
        'name',
        'description',
        'brand',
        'model',
        'serial_number',
        'inventory_number',
        'current_warehouse',
        'acquisition_cost',
        'purchase_date',
        'supplier',
        'replacement_cost',
    ):
        if field in data:
            value = data[field]
            if field in ('serial_number', 'inventory_number'):
                value = (value or '').strip()
            if field == 'name':
                value = (value or '').strip()
            setattr(asset, field, value)
    if asset.needs_review and asset.inventory_number:
        asset.needs_review = False
    if cost_changed:
        asset.cost_updated_at = timezone.now()
        asset.cost_updated_by = user if getattr(user, 'is_authenticated', False) else None
    asset.updated_by = user if getattr(user, 'is_authenticated', False) else None
    _clean(asset)

    changed_fields = {
        field: {'before': before.get(field), 'after': _asset_snapshot(asset).get(field)}
        for field in before
        if before.get(field) != _asset_snapshot(asset).get(field)
    }
    try:
        with transaction.atomic():
            asset.save()
            if warehouse_changed:
                _create_movement(
                    asset=asset,
                    user=user,
                    movement_type='transfer',
                    reason='Warehouse updated from asset form',
                    from_warehouse=original_warehouse,
                    to_warehouse=current_warehouse,
                )
            _create_version(asset, user, source='manual', changed_fields=changed_fields)
            write_audit(
                entity_type='asset',
                entity_id=asset.pk,
                action='update',
                user=user,
                before=before,
                after=_asset_snapshot(asset),
                reason='Asset updated',
                request=request,
            )
            if cost_changed:
                write_audit(
                    entity_type='cost',
                    entity_id=asset.pk,
                    action='cost_change',
                    user=user,
                    before=before,
                    after=_asset_snapshot(asset),
                    reason='Asset cost updated',
                    request=request,
                )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'Serial number and inventory number must be unique.')
    return asset


def update_asset_cost(user, asset, data, request=None):
    if not permissions.can_view_cost(user):
        _deny(
            user,
            'cost',
            asset.pk,
            'cost_change',
            'You do not have permission to change asset costs.',
            request=request,
            before=_asset_snapshot(asset),
        )
    return update_asset(user, asset, data, request=request)


def add_asset_photo(user, asset, image, caption=None, is_primary=False, request=None):
    _assert_manage_assets(user, request=request, entity_type='asset', entity_id=asset.pk)
    try:
        with transaction.atomic():
            if is_primary:
                asset.photos.filter(is_primary=True).update(is_primary=False)
            photo = AssetPhoto.objects.create(
                asset=asset,
                image=image,
                caption=caption,
                is_primary=is_primary,
                created_by=user if getattr(user, 'is_authenticated', False) else None,
            )
            write_audit(
                entity_type='asset',
                entity_id=asset.pk,
                action='update',
                user=user,
                after={'photo_id': photo.pk, 'caption': caption, 'is_primary': is_primary},
                reason='Asset photo added',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'Only one primary photo is allowed per asset.')
    return photo


def move_asset(user, asset, destination, reason, movement_type='transfer', notes=None, request=None):
    _assert_manage_assets(user, request=request, entity_type='warehouse', entity_id=asset.pk)
    _validate_warehouse(destination)
    _validate_movement_destination(destination, movement_type)
    if not reason or not reason.strip():
        raise AssetValidationError('A movement reason is required.')
    if asset.current_warehouse_id == destination.pk:
        raise AssetValidationError('The asset is already in the selected warehouse.')
    if asset.assignments.filter(returned_at__isnull=True).exists():
        raise AssetValidationError('Return or reassign the active assignment before moving this asset.')
    if asset.status in ('discontinued', 'retired') and movement_type in (
        'discontinuation',
        'retirement',
    ):
        raise AssetValidationError('The asset is already discontinued or retired.')

    before = _asset_snapshot(asset)
    try:
        with transaction.atomic():
            asset = Asset.objects.select_for_update().select_related(
                'category',
                'current_warehouse',
            ).get(pk=asset.pk)
            from_warehouse = asset.current_warehouse
            asset.current_warehouse = destination
            if movement_type == 'discontinuation':
                asset.status = 'discontinued'
            elif movement_type == 'retirement':
                asset.status = 'retired'
            elif movement_type == 'return':
                asset.status = 'available'
            asset.updated_by = user if getattr(user, 'is_authenticated', False) else None
            _clean(asset)
            asset.save()
            _create_movement(
                asset=asset,
                user=user,
                movement_type=movement_type,
                reason=reason.strip(),
                from_warehouse=from_warehouse,
                to_warehouse=destination,
                notes=notes,
            )
            _create_version(
                asset,
                user,
                source='manual',
                changed_fields={'current_warehouse_id': destination.pk, 'status': asset.status},
            )
            if movement_type == 'retirement':
                audit_action = 'retire'
            elif movement_type == 'discontinuation':
                audit_action = 'discontinue'
            else:
                audit_action = 'update'
            write_audit(
                entity_type='warehouse',
                entity_id=asset.pk,
                action=audit_action,
                user=user,
                before=before,
                after=_asset_snapshot(asset),
                reason=reason.strip(),
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'The asset could not be moved to the selected warehouse.')
    return asset


def discontinue_asset(
    user,
    asset,
    destination,
    reason,
    final_status='discontinued',
    notes=None,
    request=None,
):
    if final_status not in ('discontinued', 'retired'):
        raise AssetValidationError('Final status must be discontinued or retired.')
    movement_type = 'retirement' if final_status == 'retired' else 'discontinuation'
    return move_asset(
        user,
        asset,
        destination,
        reason,
        movement_type=movement_type,
        notes=notes,
        request=request,
    )


def assign_asset(
    user,
    asset,
    employee,
    location=None,
    assigned_at=None,
    observations=None,
    request=None,
):
    _assert_assign_assets(user, request=request, entity_type='assignment', entity_id=asset.pk)
    location = location or employee.Location
    if not location or not location.is_active:
        raise AssetValidationError('Select an active assignment location.')
    if not employee.is_active:
        raise AssetValidationError('The employee must be active.')
    actor_employee = permissions.get_employee(user)
    if permissions.is_manager(user) and (
        not actor_employee
        or not actor_employee.Location_id
        or actor_employee.Location_id != location.pk
    ):
        _deny(
            user,
            'assignment',
            asset.pk,
            'assign',
            'Managers can only assign assets within their exact location.',
            request=request,
        )
    if permissions.is_manager(user) and not asset.current_warehouse.is_central:
        _deny(
            user,
            'assignment',
            asset.pk,
            'assign',
            'Managers can only assign available assets from the central warehouse.',
            request=request,
        )
    _validate_employee_location(employee, location)

    try:
        with transaction.atomic():
            asset = Asset.objects.select_for_update().select_related(
                'category',
                'current_warehouse',
            ).get(pk=asset.pk)
            if not asset.is_active or asset.status != 'available':
                raise AssetValidationError('Only available assets can be assigned.')
            if asset.needs_review:
                raise AssetValidationError('Complete the inventory number before assigning this asset.')
            if asset.assignments.filter(returned_at__isnull=True).exists():
                raise AssetValidationError('This asset already has an active assignment.')
            assignment = AssetAssignment.objects.create(
                asset=asset,
                employee=employee,
                location=location,
                assigned_at=assigned_at or timezone.now(),
                assigned_by=user if getattr(user, 'is_authenticated', False) else None,
                observations=observations,
            )
            asset.status = 'assigned'
            asset.updated_by = user if getattr(user, 'is_authenticated', False) else None
            asset.save(update_fields=('status', 'updated_by', 'updated_at'))
            _create_movement(
                asset=asset,
                user=user,
                movement_type='exit',
                reason=f'Assigned to {employee}',
                from_warehouse=asset.current_warehouse,
            )
            write_audit(
                entity_type='assignment',
                entity_id=assignment.pk,
                action='assign',
                user=user,
                after=_assignment_snapshot(assignment),
                reason=f'Asset assigned to {employee}',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'This asset already has an active assignment.')
    return assignment


def return_assignment(
    user,
    assignment,
    reason,
    returned_at=None,
    final_status='available',
    destination_warehouse=None,
    request=None,
):
    _assert_assign_assets(user, request=request, entity_type='assignment', entity_id=assignment.pk)
    if assignment.returned_at:
        raise AssetValidationError('This assignment is already closed.')
    if not reason or not reason.strip():
        raise AssetValidationError('A return reason is required.')
    if permissions.is_manager(user):
        actor_employee = permissions.get_employee(user)
        if not actor_employee or actor_employee.Location_id != assignment.location_id:
            _deny(
                user,
                'assignment',
                assignment.pk,
                'unassign',
                'Managers can only return assets within their exact location.',
                request=request,
            )
    if final_status not in ('available', 'maintenance', 'discontinued', 'retired'):
        raise AssetValidationError('Invalid final status.')
    if final_status in ('discontinued', 'retired') and not permissions.can_manage_assets(user):
        _deny(
            user,
            'assignment',
            assignment.pk,
            'discontinue',
            'Only administrators can discontinue or retire assets.',
            request=request,
        )
    if destination_warehouse:
        _validate_warehouse(destination_warehouse)

    try:
        with transaction.atomic():
            assignment = AssetAssignment.objects.select_for_update(of=('self',)).select_related(
                'asset',
                'employee',
                'location',
            ).get(pk=assignment.pk)
            asset = Asset.objects.select_for_update().select_related('current_warehouse').get(
                pk=assignment.asset_id,
            )
            before = _assignment_snapshot(assignment)
            before_asset = _asset_snapshot(asset)
            returned_at = returned_at or timezone.now()
            _validate_chronology(assignment.assigned_at, returned_at)
            assignment.returned_at = returned_at
            assignment.returned_by = user if getattr(user, 'is_authenticated', False) else None
            assignment.return_reason = reason.strip()
            assignment.final_status = final_status
            assignment.save()
            destination = destination_warehouse or asset.current_warehouse
            _validate_return_status_destination(final_status, destination)
            asset.current_warehouse = destination
            asset.status = final_status
            asset.updated_by = user if getattr(user, 'is_authenticated', False) else None
            asset.save()
            _create_version(
                asset,
                user,
                source='manual',
                changed_fields={
                    'status': {'before': before_asset.get('status'), 'after': asset.status},
                    'current_warehouse_id': {
                        'before': before_asset.get('current_warehouse_id'),
                        'after': asset.current_warehouse_id,
                    },
                },
            )
            _create_movement(
                asset=asset,
                user=user,
                movement_type='return',
                reason=reason.strip(),
                to_warehouse=destination,
            )
            write_audit(
                entity_type='assignment',
                entity_id=assignment.pk,
                action='return',
                user=user,
                before=before,
                after=_assignment_snapshot(assignment),
                reason=reason.strip(),
                request=request,
            )
            if final_status == 'retired':
                asset_action = 'retire'
            elif final_status == 'discontinued':
                asset_action = 'discontinue'
            else:
                asset_action = 'return'
            write_audit(
                entity_type='asset',
                entity_id=asset.pk,
                action=asset_action,
                user=user,
                before=before_asset,
                after=_asset_snapshot(asset),
                reason=reason.strip(),
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'The assignment could not be closed.')
    return assignment


def reassign_asset(
    user,
    asset,
    employee,
    location,
    reason,
    assigned_at=None,
    observations=None,
    request=None,
):
    _assert_assign_assets(user, request=request, entity_type='assignment', entity_id=asset.pk)
    if not employee.is_active:
        raise AssetValidationError('The employee must be active.')
    if not location or not location.is_active:
        raise AssetValidationError('Select an active assignment location.')
    actor_employee = permissions.get_employee(user)
    if permissions.is_manager(user) and (
        not actor_employee
        or not actor_employee.Location_id
        or actor_employee.Location_id != location.pk
    ):
        _deny(
            user,
            'assignment',
            asset.pk,
            'assign',
            'Managers can only reassign assets within their exact location.',
            request=request,
        )
    if not reason or not reason.strip():
        raise AssetValidationError('A reassignment reason is required.')
    _validate_employee_location(employee, location)

    try:
        with transaction.atomic():
            asset = Asset.objects.select_for_update().select_related('category').get(pk=asset.pk)
            current = asset.assignments.select_for_update(of=('self',)).select_related(
                'employee',
                'location',
            ).filter(returned_at__isnull=True).first()
            if not current:
                raise AssetValidationError('This asset has no active assignment to reassign.')
            if permissions.is_manager(user) and current.location_id != actor_employee.Location_id:
                _deny(
                    user,
                    'assignment',
                    current.pk,
                    'assign',
                    'Managers can only reassign assets within their exact location.',
                    request=request,
                )
            now = assigned_at or timezone.now()
            _validate_chronology(current.assigned_at, now)
            before = _assignment_snapshot(current)
            current.returned_at = now
            current.returned_by = user if getattr(user, 'is_authenticated', False) else None
            current.return_reason = reason.strip()
            current.final_status = 'assigned'
            current.save()
            new_assignment = AssetAssignment.objects.create(
                asset=asset,
                employee=employee,
                location=location,
                assigned_at=now,
                assigned_by=user if getattr(user, 'is_authenticated', False) else None,
                observations=observations,
            )
            asset.status = 'assigned'
            asset.updated_by = user if getattr(user, 'is_authenticated', False) else None
            asset.save(update_fields=('status', 'updated_by', 'updated_at'))
            write_audit(
                entity_type='assignment',
                entity_id=current.pk,
                action='unassign',
                user=user,
                before=before,
                after=_assignment_snapshot(current),
                reason=f'Reassigned to {employee}',
                request=request,
            )
            write_audit(
                entity_type='assignment',
                entity_id=new_assignment.pk,
                action='assign',
                user=user,
                after=_assignment_snapshot(new_assignment),
                reason=f'Reassigned from {current.employee}',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'The asset could not be reassigned.')
    return new_assignment


def set_cost_manager(user, employee, enabled, request=None):
    _assert_manage_assets(user, request=request, entity_type='cost', entity_id=employee.pk)
    if employee.user_id and employee.user_id == user.pk:
        _deny(
            user,
            'cost',
            employee.pk,
            'denied',
            'You cannot change your own asset cost permission.',
            request=request,
        )
    if not permissions.can_grant_cost(user):
        _deny(
            user,
            'cost',
            employee.pk,
            'denied',
            'Only super administrators or users with asset cost permission can change it.',
            request=request,
        )
    if not employee.is_active or employee.is_read_only or not (
        employee.is_admin or employee.is_superAdmin
    ):
        raise AssetValidationError(
            'Asset cost permission can only be assigned to active administrators.'
        )
    before = {'is_asset_cost_manager': employee.is_asset_cost_manager}
    with transaction.atomic():
        employee.is_asset_cost_manager = bool(enabled)
        employee.save(update_fields=('is_asset_cost_manager',))
        write_audit(
            entity_type='cost',
            entity_id=employee.pk,
            action='cost_change',
            user=user,
            before=before,
            after={'is_asset_cost_manager': employee.is_asset_cost_manager},
            reason='Asset cost permission updated',
            request=request,
        )
    return employee


CAPTURE_ALLOWED_FIELDS = {
    'asset_id',
    'serial_number',
    'brand',
    'model',
    'hostname',
    'os_name',
    'os_version',
    'architecture',
    'processor',
    'cores',
    'threads',
    'ram_total_mb',
    'disks',
    'gpu',
    'mac_addresses',
    'agent_version',
    'captured_at',
    'software',
}
SOFTWARE_MAX_ITEMS = 1500
SOFTWARE_SUMMARY_LIMIT = 50
CAPTURE_FORBIDDEN_FIELDS = {
    'inventory_number',
    'acquisition_cost',
    'replacement_cost',
    'purchase_date',
    'supplier',
    'supplier_id',
    'cost',
    'cost_center',
    'depreciation',
}


def _hash_capture_token(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def _capture_text(value, field_name, max_length):
    if value is None:
        return None
    if isinstance(value, (list, dict)):
        raise AssetValidationError(f'{field_name} must be a text value.')
    text = str(value).strip()
    if not text:
        return None
    if len(text) > max_length:
        raise AssetValidationError(f'{field_name} must be at most {max_length} characters.')
    return text


GENERIC_BRAND_MODEL = {
    'TOBEFILLEDBYO.E.M.',
    'TOBEFILLEDBYOEM',
    'DEFAULTSTRING',
    'SYSTEMMANUFACTURER',
    'SYSTEMPRODUCTNAME',
    'SYSTEMMODEL',
    'OEM',
    'O.E.M.',
    'NONE',
    'N/A',
    'NA',
    'NOTAPPLICABLE',
    'NOTSPECIFIED',
    'INVALID',
    'UNKNOWN',
}


def _capture_brand_model(value, field_name):
    text = _capture_text(value, field_name, 120)
    if text and ''.join(text.split()).upper() in GENERIC_BRAND_MODEL:
        return None
    return text


def _fill_brand_model(asset, values, user):
    llenados = {}
    for field in ('brand', 'model'):
        valor = values.get(field)
        actual = getattr(asset, field)
        if valor and not (actual or '').strip():
            llenados[field] = (actual, valor)
            setattr(asset, field, valor)
    if llenados:
        asset.updated_by = user
        asset.save(update_fields=(*llenados, 'updated_by', 'updated_at'))
    return llenados


def _capture_int(value, field_name):
    if value is None or value == '':
        return None
    if isinstance(value, bool):
        raise AssetValidationError(f'{field_name} must be a positive integer.')
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise AssetValidationError(f'{field_name} must be a positive integer.')
    if number < 0:
        raise AssetValidationError(f'{field_name} must be a positive integer.')
    return number


def _capture_list(value, field_name):
    if value is None:
        return []
    if not isinstance(value, list):
        raise AssetValidationError(f'{field_name} must be a list.')
    return value


def _capture_datetime(value, field_name):
    if value in (None, ''):
        return timezone.now()
    if not isinstance(value, str):
        raise AssetValidationError(f'{field_name} must be an ISO-8601 datetime.')
    parsed = parse_datetime(value.replace('Z', '+00:00'))
    if not parsed:
        raise AssetValidationError(f'{field_name} must be an ISO-8601 datetime.')
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def _software_text(value, max_length):
    if value is None or isinstance(value, (list, dict, bool)):
        return None
    texto = str(value).strip()
    return texto[:max_length] or None


def _software_date(value):
    texto = _software_text(value, 20)
    if not texto:
        return None
    for formato in ('%Y%m%d', '%Y-%m-%d'):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    return None


def _capture_software(value):
    if value is None:
        return None
    if not isinstance(value, list):
        raise AssetValidationError('software must be a list.')
    if len(value) > SOFTWARE_MAX_ITEMS:
        raise AssetValidationError(f'software must have at most {SOFTWARE_MAX_ITEMS} programs.')
    programas = {}
    for entrada in value:
        if not isinstance(entrada, dict):
            continue
        nombre = _software_text(entrada.get('name'), 255)
        if not nombre:
            continue
        version = _software_text(entrada.get('version'), 100)
        clave = (nombre.lower(), (version or '').lower())
        if clave in programas:
            continue
        programas[clave] = {
            'name': nombre,
            'version': version,
            'publisher': _software_text(entrada.get('publisher'), 255),
            'install_date': _software_date(entrada.get('install_date')),
        }
    return list(programas.values())


def _software_label(name, version):
    return f'{name} {version}' if version else name


def _replace_computer_software(asset, programas, source, captured_at):
    if programas is None:
        return None, None
    anteriores = {
        _software_label(nombre, version)
        for nombre, version in asset.software_items.values_list('name', 'version')
    }
    asset.software_items.all().delete()
    ComputerSoftware.objects.bulk_create(
        [
            ComputerSoftware(asset=asset, capture_source=source, captured_at=captured_at, **programa)
            for programa in programas
        ]
    )
    actuales = {_software_label(programa['name'], programa['version']) for programa in programas}
    agregados = sorted(actuales - anteriores)
    quitados = sorted(anteriores - actuales)
    resumen = {
        'count': len(programas),
        'added_count': len(agregados),
        'removed_count': len(quitados),
        'added': agregados[:SOFTWARE_SUMMARY_LIMIT],
        'removed': quitados[:SOFTWARE_SUMMARY_LIMIT],
    }
    return resumen, len(anteriores)


def _capture_raw_payload(payload):
    return {campo: valor for campo, valor in payload.items() if campo != 'software'}


def _capture_payload_values(payload, allowed=CAPTURE_ALLOWED_FIELDS):
    if not isinstance(payload, dict):
        raise AssetValidationError('The capture payload must be a JSON object.')
    forbidden = sorted(CAPTURE_FORBIDDEN_FIELDS.intersection(payload))
    if forbidden:
        raise AssetValidationError(
            'Agent capture cannot modify inventory or cost fields: '
            + ', '.join(forbidden)
        )
    unexpected = sorted(set(payload) - allowed)
    if unexpected:
        raise AssetValidationError(
            'Unexpected capture fields: ' + ', '.join(unexpected)
        )
    asset_id = _capture_int(payload.get('asset_id'), 'asset_id')
    return {
        'asset_id': asset_id,
        'serial_number': _capture_text(payload.get('serial_number'), 'serial_number', 120),
        'brand': _capture_brand_model(payload.get('brand'), 'brand'),
        'model': _capture_brand_model(payload.get('model'), 'model'),
        'hostname': _capture_text(payload.get('hostname'), 'hostname', 150),
        'os_name': _capture_text(payload.get('os_name'), 'os_name', 100),
        'os_version': _capture_text(payload.get('os_version'), 'os_version', 100),
        'architecture': _capture_text(payload.get('architecture'), 'architecture', 50),
        'processor': _capture_text(payload.get('processor'), 'processor', 200),
        'cores': _capture_int(payload.get('cores'), 'cores'),
        'threads': _capture_int(payload.get('threads'), 'threads'),
        'ram_total_mb': _capture_int(payload.get('ram_total_mb'), 'ram_total_mb'),
        'disks': _capture_list(payload.get('disks'), 'disks'),
        'gpu': _capture_text(payload.get('gpu'), 'gpu', 200),
        'mac_addresses': _capture_list(payload.get('mac_addresses'), 'mac_addresses'),
        'agent_version': _capture_text(payload.get('agent_version'), 'agent_version', 50),
        'captured_at': _capture_datetime(payload.get('captured_at'), 'captured_at'),
        'software': _capture_software(payload.get('software')),
    }


def _computer_detail_snapshot(detail):
    if not detail:
        return {}
    return {
        'os_name': detail.os_name,
        'os_version': detail.os_version,
        'architecture': detail.architecture,
        'hostname': detail.hostname,
        'processor': detail.processor,
        'cores': detail.cores,
        'threads': detail.threads,
        'ram_total_mb': detail.ram_total_mb,
        'disks': detail.disks,
        'gpu': detail.gpu,
        'mac_addresses': detail.mac_addresses,
        'device_type': detail.device_type,
        'peripherals': detail.peripherals,
        'detected_serial_number': detail.detected_serial_number,
        'agent_version': detail.agent_version,
        'capture_source': detail.capture_source,
        'captured_at': detail.captured_at,
        'received_at': detail.received_at,
    }


def issue_capture_device(
    user,
    device_name,
    device_identifier,
    created_by=None,
    request=None,
    expires_in_days=30,
):
    if not permissions.can_manage_assets(created_by):
        _deny(
            created_by if getattr(created_by, 'is_authenticated', False) else None,
            'capture_device',
            'permission',
            'create',
            'You do not have permission to issue capture device tokens.',
            request=request,
        )
    if not user or not getattr(user, 'is_authenticated', False) or not user.is_active:
        raise AssetValidationError('Select an active user for the capture device.')
    device_name = (device_name or '').strip()
    device_identifier = (device_identifier or '').strip()
    if not device_name or not device_identifier:
        raise AssetValidationError('Device name and identifier are required.')
    if len(device_name) > 150 or len(device_identifier) > 150:
        raise AssetValidationError('Device name and identifier must be at most 150 characters.')
    expires_at = _capture_expiry(expires_in_days)
    token = secrets.token_urlsafe(32)
    try:
        with transaction.atomic():
            device = CaptureDevice.objects.create(
                expires_at=expires_at,
                user=user,
                device_name=device_name,
                device_identifier=device_identifier,
                token_hash=_hash_capture_token(token),
                is_active=True,
                created_by=created_by,
            )
            write_audit(
                entity_type='capture_device',
                entity_id=device.pk,
                action='create',
                user=created_by,
                after={
                    'device_name': device.device_name,
                    'device_identifier': device.device_identifier,
                    'user_id': device.user_id,
                    'is_active': device.is_active,
                    'expires_at': device.expires_at,
                },
                reason='Capture device token issued',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'The device identifier or token is already registered.')
    return device, token


def _capture_expiry(expires_in_days):
    if expires_in_days is None:
        return None
    if isinstance(expires_in_days, bool) or not isinstance(expires_in_days, int) or expires_in_days <= 0:
        raise AssetValidationError('Select a valid token expiry.')
    return timezone.now() + timedelta(days=expires_in_days)


def _capture_device_state(device):
    return {
        'is_active': device.is_active,
        'revoked_at': device.revoked_at,
        'expires_at': device.expires_at,
    }


def renew_capture_device(actor, device, expires_in_days=30, request=None):
    if not device:
        raise AssetValidationError('Select a capture device.')
    if not permissions.can_manage_assets(actor):
        _deny(
            actor if getattr(actor, 'is_authenticated', False) else None,
            'capture_device',
            device.pk,
            'update',
            'You do not have permission to renew capture device tokens.',
            request=request,
        )
    if not device.user.is_active:
        raise AssetValidationError('Select an active user for the capture device.')
    expires_at = _capture_expiry(expires_in_days)
    token = secrets.token_urlsafe(32)
    with transaction.atomic():
        before = _capture_device_state(device)
        device.token_hash = _hash_capture_token(token)
        device.is_active = True
        device.revoked_at = None
        device.expires_at = expires_at
        device.save(update_fields=('token_hash', 'is_active', 'revoked_at', 'expires_at'))
        write_audit(
            entity_type='capture_device',
            entity_id=device.pk,
            action='update',
            user=actor,
            before=before,
            after=_capture_device_state(device),
            reason='Capture device token renewed',
            request=request,
        )
    return device, token


def revoke_capture_device(actor, device, request=None):
    if not device:
        raise AssetValidationError('Select a capture device.')
    if not permissions.can_manage_assets(actor):
        _deny(
            actor if getattr(actor, 'is_authenticated', False) else None,
            'capture_device',
            device.pk,
            'revoke_token',
            'You do not have permission to revoke capture device tokens.',
            request=request,
        )
    before = {
        'is_active': device.is_active,
        'revoked_at': device.revoked_at,
    }
    with transaction.atomic():
        device.is_active = False
        device.revoked_at = timezone.now()
        device.save(update_fields=('is_active', 'revoked_at'))
        write_audit(
            entity_type='capture_device',
            entity_id=device.pk,
            action='revoke_token',
            user=actor,
            before=before,
            after={'is_active': device.is_active, 'revoked_at': device.revoked_at},
            reason='Capture device token revoked',
            request=request,
        )
    return device


def authenticate_capture_device(token, request=None):
    if not token:
        return None
    device = CaptureDevice.objects.select_related('user').filter(
        token_hash=_hash_capture_token(token),
        is_active=True,
        revoked_at__isnull=True,
        user__is_active=True,
    ).filter(Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())).first()
    if not device:
        return None
    device.last_seen_at = timezone.now()
    device.save(update_fields=('last_seen_at',))
    return device


def _deny_capture(device, code, message, serial_number, request):
    write_audit(
        entity_type='capture_device',
        entity_id=device.pk,
        action='denied',
        user=device.user,
        capture_device=device,
        after={'code': code, 'serial_number': serial_number},
        reason=message[:250],
        request=request,
    )
    raise AssetValidationError(message)


def capture_asset(device, payload, request=None):
    if not device or not device.is_active or device.revoked_at or not device.user.is_active:
        raise AssetValidationError('The capture device is not authorized.')
    try:
        values = _capture_payload_values(payload)
    except AssetValidationError as exc:
        write_audit(
            entity_type='capture_device',
            entity_id=device.pk,
            action='denied',
            user=device.user,
            capture_device=device,
            after={'payload_keys': sorted(payload) if isinstance(payload, dict) else []},
            reason=str(exc),
            request=request,
        )
        raise
    detected_raw = (values['serial_number'] or '').strip()
    detected = _normalize_serial(detected_raw)
    if not values['asset_id'] and _is_generic_serial(detected):
        _deny_capture(
            device,
            'serial_generic',
            f"This computer reports no usable serial number ({detected_raw or 'empty'}). "
            'Send the asset_id of the asset to update.',
            detected_raw,
            request,
        )
    serial_to_register = ''
    if values['asset_id']:
        target = Asset.objects.filter(
            pk=values['asset_id'],
            category__kind__in=('computer', 'tablet'),
        ).only('serial_number').first()
        registered = _normalize_serial(target.serial_number) if target else ''
        if target and not _is_generic_serial(registered):
            if detected != registered:
                _deny_capture(
                    device,
                    'serial_mismatch',
                    f"This computer's serial number ({detected_raw or 'empty'}) does not match asset "
                    f'#{target.pk} ({target.serial_number.strip()}). Check the asset ID.',
                    detected_raw,
                    request,
                )
        elif target and not _is_generic_serial(detected):
            owner = Asset.objects.filter(serial_number__iexact=detected_raw).exclude(pk=target.pk).first()
            if owner:
                _deny_capture(
                    device,
                    'serial_in_use',
                    f'The serial number {detected_raw} is already registered for asset #{owner.pk}. '
                    'Check the asset ID.',
                    detected_raw,
                    request,
                )
            serial_to_register = detected_raw

    now = timezone.now()
    created = False
    before_detail = {}
    with transaction.atomic():
        asset = None
        if values['asset_id']:
            asset = Asset.objects.select_for_update().select_related(
                'category',
                'current_warehouse',
            ).filter(pk=values['asset_id']).first()
            if not asset:
                raise AssetValidationError('The requested asset does not exist.')
        elif values['serial_number']:
            asset = Asset.objects.select_for_update().select_related(
                'category',
                'current_warehouse',
            ).filter(serial_number__iexact=values['serial_number'].strip()).first()

        if asset:
            if asset.category.kind not in ('computer', 'tablet'):
                raise AssetValidationError('Agent capture only applies to computer or tablet assets.')
            detail = ComputerAssetDetail.objects.filter(asset=asset).first()
            before_detail = _computer_detail_snapshot(detail)
            if not detail:
                detail = ComputerAssetDetail(asset=asset)
        else:
            category = AssetCategory.objects.filter(
                kind__in=('computer', 'tablet'),
                is_active=True,
            ).order_by('id').first()
            if not category:
                raise AssetValidationError('No active computer or tablet category is available.')
            warehouse = Warehouse.objects.filter(
                is_central=True,
                is_active=True,
            ).order_by('id').first()
            if not warehouse:
                raise AssetValidationError('No active central warehouse is available.')
            asset = Asset(
                category=category,
                name=values['hostname'] or values['serial_number'] or 'Draft asset',
                serial_number=values['serial_number'] or '',
                inventory_number='',
                status='available',
                needs_review=True,
                current_warehouse=warehouse,
                created_by=device.user,
                updated_by=device.user,
            )
            asset.save()
            detail = ComputerAssetDetail(asset=asset)
            created = True
            _create_movement(
                asset,
                device.user,
                'entry',
                'Agent capture draft',
                to_warehouse=warehouse,
                notes=f'Draft created by {device.device_name}',
            )

        registered_serial = None
        if serial_to_register and not created and not asset.serial_number.strip():
            registered_serial = (asset.serial_number, serial_to_register)
            asset.serial_number = serial_to_register
            asset.updated_by = device.user
            asset.save(update_fields=('serial_number', 'updated_by', 'updated_at'))
        marca_modelo = _fill_brand_model(asset, values, device.user)
        for field in COMPUTER_TECHNICAL_FIELDS:
            if values[field] not in (None, '', [], {}):
                setattr(detail, field, values[field])
        detail.detected_serial_number = values['serial_number']
        detail.agent_version = values['agent_version'] or detail.agent_version
        detail.capture_source = 'agent'
        detail.captured_at = values['captured_at']
        detail.received_at = now
        detail.raw_payload = _capture_raw_payload(payload)
        detail.updated_by = device.user
        detail.save()
        software, software_anterior = _replace_computer_software(
            asset,
            values['software'],
            'agent',
            values['captured_at'],
        )

        after_detail = _computer_detail_snapshot(detail)
        audit_before = dict(before_detail)
        audit_after = dict(after_detail)
        if registered_serial:
            audit_before['serial_number'], audit_after['serial_number'] = registered_serial
        for field, (antes, despues) in marca_modelo.items():
            audit_before[field], audit_after[field] = antes, despues
        changed_fields = {
            'agent_capture': True,
            'created': created,
            'agent_version': values['agent_version'],
            'captured_at': values['captured_at'],
            'technical': after_detail,
        }
        if registered_serial:
            changed_fields['serial_number'] = registered_serial[1]
        if marca_modelo:
            changed_fields['asset'] = {field: despues for field, (_, despues) in marca_modelo.items()}
        if software:
            changed_fields['software'] = software
            audit_before['software_count'] = software_anterior
            audit_after['software'] = software
        _create_version(
            asset,
            device.user,
            source='agent',
            changed_fields=changed_fields,
        )
        write_audit(
            entity_type='asset',
            entity_id=asset.pk,
            action='agent_capture',
            user=device.user,
            capture_device=device,
            before=audit_before,
            after=audit_after,
            reason=f'Agent capture received from {device.device_name}',
            request=request,
        )
        if created:
            updated_fields = [
                field
                for field in COMPUTER_TECHNICAL_FIELDS
                if after_detail.get(field) not in (None, '', [], {})
            ]
        else:
            updated_fields = [
                field
                for field in COMPUTER_TECHNICAL_FIELDS
                if before_detail.get(field) != after_detail.get(field)
            ]
        updated_fields.extend(marca_modelo)
        if software and (software['added_count'] or software['removed_count']):
            updated_fields.append('software')
        missing_fields = [
            field
            for field in COMPUTER_TECHNICAL_FIELDS
            if after_detail.get(field) in (None, '', [], {})
        ]
    return asset, created, {
        'updated_fields': updated_fields,
        'missing_fields': missing_fields,
    }


SELF_SCAN_TICKET_MINUTES = 30
SELF_SCAN_TICKETS_PER_HOUR = 10
GENERIC_SERIALS = {
    'TOBEFILLEDBYO.E.M.',
    'TOBEFILLEDBYOEM',
    'DEFAULTSTRING',
    'SYSTEMSERIALNUMBER',
    'CHASSISSERIALNUMBER',
    'NONE',
    'N/A',
    'NA',
    'NOTAPPLICABLE',
    'NOTSPECIFIED',
    'INVALID',
    'UNKNOWN',
    '123456789',
    '0123456789',
    '1234567890',
    'XXXXXXXXXX',
}
SELF_SCAN_TICKET_ERRORS = {
    'invalid_ticket': 'The scan link is not valid. Request a new scan from My Assets.',
    'ticket_expired': 'The scan link has expired. Request a new scan from My Assets.',
    'ticket_used': 'This file was already used. Request a new scan from My Assets.',
    'ticket_cancelled': 'This scan was cancelled in My Assets. Request a new scan there and run the new file.',
}


class SelfScanError(AssetServiceError):
    def __init__(self, code, message, status):
        super().__init__(message)
        self.code = code
        self.status = status


def _normalize_serial(value):
    return ''.join(str(value or '').split()).upper()


def _is_generic_serial(normalized):
    return not normalized or normalized in GENERIC_SERIALS or set(normalized) <= {'0'}


def _require_self_scan_enabled():
    if not getattr(settings, 'ASSETS_SELF_SCAN_ENABLED', True):
        raise SelfScanError('disabled', 'Self-scan is not enabled.', 404)


def _self_scan_deny(user, asset, code, message, status, request=None, ticket=None, after=None):
    write_audit(
        entity_type='asset',
        entity_id=asset.pk,
        action='denied',
        user=user,
        after=dict(after or {}, code=code),
        reason=message[:250],
        request=request,
        capture_ticket=ticket,
    )
    raise SelfScanError(code, message, status)


def issue_scan_ticket(user, assignment, request=None):
    _require_self_scan_enabled()
    asset = assignment.asset
    employee = permissions.get_employee(user)
    if not employee:
        _self_scan_deny(
            user,
            asset,
            'no_employee',
            'Only active employees can scan their assigned computers.',
            403,
            request,
        )
    if not permissions.can_self_scan(employee, assignment):
        _self_scan_deny(
            user,
            asset,
            'not_eligible',
            'You can only scan computers or tablets currently assigned to you.',
            403,
            request,
            after={'assignment_id': assignment.pk},
        )
    now = timezone.now()
    recent = CaptureTicket.objects.filter(user=user, created_at__gte=now - timedelta(hours=1)).count()
    if recent >= SELF_SCAN_TICKETS_PER_HOUR:
        _self_scan_deny(
            user,
            asset,
            'rate_limited',
            f'You can request up to {SELF_SCAN_TICKETS_PER_HOUR} scans per hour. Try again later.',
            429,
            request,
        )
    token = secrets.token_urlsafe(32)
    ticket = None
    with transaction.atomic():
        AssetAssignment.objects.select_for_update().filter(pk=assignment.pk).first()
        open_tickets = CaptureTicket.objects.filter(
            user=user,
            asset=asset,
            result='pending',
            used_at__isnull=True,
        )
        open_tickets.filter(expires_at__lte=now).update(result='expired', result_code='ticket_expired')
        if not open_tickets.filter(expires_at__gt=now).exists():
            ticket = _create_scan_ticket(user, assignment, token, now, request)
    if ticket is None:
        _self_scan_deny(
            user,
            asset,
            'scan_in_progress',
            'A scan is already waiting for this computer. Run the file you downloaded, '
            'or cancel the scan in My Assets to request a new one.',
            409,
            request,
        )
    return ticket, token


def _create_scan_ticket(user, assignment, token, now, request=None):
    asset = assignment.asset
    ticket = CaptureTicket.objects.create(
        user=user,
        asset=asset,
        assignment=assignment,
        token_hash=_hash_capture_token(token),
        expires_at=now + timedelta(minutes=SELF_SCAN_TICKET_MINUTES),
        created_ip=_request_meta(request).get('ip_address'),
    )
    write_audit(
        entity_type='asset',
        entity_id=asset.pk,
        action='issue_scan_ticket',
        user=user,
        after={
            'ticket_id': ticket.pk,
            'assignment_id': assignment.pk,
            'expires_at': ticket.expires_at,
        },
        reason='Self-scan ticket issued',
        request=request,
        capture_ticket=ticket,
    )
    return ticket


def cancel_scan_ticket(user, ticket, request=None):
    if ticket.user_id != getattr(user, 'pk', None):
        raise SelfScanError('not_found', 'Scan request not found.', 404)
    with transaction.atomic():
        locked = CaptureTicket.objects.select_for_update().get(pk=ticket.pk)
        esperando = locked.is_awaiting_confirmation(timezone.now())
        if not esperando and (locked.result != 'pending' or locked.used_at is not None):
            raise SelfScanError('not_pending', 'This scan already finished and cannot be cancelled.', 409)
        locked.result = 'cancelled'
        locked.result_code = 'transfer_declined' if esperando else 'cancelled'
        locked.pending_payload = {}
        locked.save(update_fields=('result', 'result_code', 'pending_payload'))
        entity_type, entity_id = _ticket_entity(locked)
        write_audit(
            entity_type=entity_type,
            entity_id=entity_id,
            action='cancel_scan_ticket',
            user=user,
            after={'ticket_id': locked.pk, 'purpose': locked.purpose},
            reason='Transfer declined' if esperando else 'Self-scan ticket cancelled',
            request=request,
            capture_ticket=locked,
        )
    return locked


def _consume_scan_ticket(token, now, purpose='self_scan'):
    if not token:
        return None, 'invalid_ticket'
    with transaction.atomic():
        ticket = (
            CaptureTicket.objects.select_for_update()
            .filter(token_hash=_hash_capture_token(token), purpose=purpose)
            .first()
        )
        if ticket is None:
            return None, 'invalid_ticket'
        if ticket.is_usable(now):
            ticket.used_at = now
            ticket.save(update_fields=('used_at',))
            return ticket, None
        if ticket.result == 'pending' and ticket.used_at is None:
            ticket.result = 'expired'
            ticket.result_code = 'ticket_expired'
            ticket.save(update_fields=('result', 'result_code'))
        if ticket.result == 'expired':
            return ticket, 'ticket_expired'
        if ticket.result == 'cancelled':
            return ticket, 'ticket_cancelled'
        return ticket, 'ticket_used'


def _reject_scan_ticket(ticket, code, message, status, request=None, payload=None, serials=None):
    ticket.result = 'rejected'
    ticket.result_code = code
    ticket.result_detail = message[:300]
    ticket.save(update_fields=('result', 'result_code', 'result_detail'))
    _self_scan_deny(
        ticket.user,
        ticket.asset,
        code,
        message,
        status,
        request,
        ticket,
        after={
            'payload_keys': sorted(payload) if isinstance(payload, dict) else [],
            'serials': serials,
        },
    )


def _validate_self_scan(ticket, payload, request=None):
    try:
        values = _capture_payload_values(payload)
    except AssetValidationError as exc:
        _reject_scan_ticket(ticket, 'invalid_payload', str(exc), 400, request, payload)
    if values['asset_id'] and values['asset_id'] != ticket.asset_id:
        _reject_scan_ticket(
            ticket,
            'asset_mismatch',
            'This scan link belongs to a different asset.',
            400,
            request,
            payload,
        )
    assignment = AssetAssignment.objects.select_related('asset__category').get(pk=ticket.assignment_id)
    asset = assignment.asset
    employee = permissions.get_employee(ticket.user)
    if not ticket.user.is_active or not permissions.can_self_scan(employee, assignment):
        _reject_scan_ticket(
            ticket,
            'assignment_inactive',
            'This computer is no longer assigned to you. Contact an administrator.',
            403,
            request,
            payload,
        )
    registered = _normalize_serial(asset.serial_number)
    detected_raw = (values['serial_number'] or '').strip()
    detected = _normalize_serial(detected_raw)
    if not registered:
        _reject_scan_ticket(
            ticket,
            'serial_missing',
            'This asset has no registered serial number, so the scan cannot be verified. '
            'Ask an administrator to register the serial number of this computer.',
            403,
            request,
            payload,
        )
    if _is_generic_serial(detected):
        _reject_scan_ticket(
            ticket,
            'serial_generic',
            f'This computer reports a generic serial number ({detected_raw or "empty"}) '
            'that cannot be verified. Ask an administrator to check this computer.',
            403,
            request,
            payload,
            serials={'detected': detected_raw, 'registered': None},
        )
    if detected != registered:
        _reject_scan_ticket(
            ticket,
            'serial_mismatch',
            f'The serial number of this computer ({detected_raw}) does not match the serial number '
            f'registered for this asset ({asset.serial_number.strip()}). Run the scan on your assigned '
            'computer or ask an administrator to check the registered serial number.',
            403,
            request,
            payload,
            serials={'detected': detected_raw, 'registered': asset.serial_number.strip()},
        )
    return values


def _apply_scan_detail(asset, values, payload, user, ticket, now, request=None, fields=COMPUTER_TECHNICAL_FIELDS):
    detail = ComputerAssetDetail.objects.filter(asset=asset).first()
    before = _computer_detail_snapshot(detail)
    if detail is None:
        detail = ComputerAssetDetail(asset=asset)
    marca_modelo = _fill_brand_model(asset, values, user)
    for field in fields:
        if values[field] not in (None, '', [], {}):
            setattr(detail, field, values[field])
    detail.detected_serial_number = values['serial_number']
    detail.agent_version = values['agent_version'] or detail.agent_version
    detail.capture_source = 'self_scan'
    detail.captured_at = values['captured_at']
    detail.received_at = now
    detail.raw_payload = _capture_raw_payload(payload)
    detail.updated_by = user
    detail.save()
    software, software_anterior = _replace_computer_software(
        asset,
        values['software'],
        'self_scan',
        values['captured_at'],
    )
    after = _computer_detail_snapshot(detail)
    updated_fields = [field for field in fields if before.get(field) != after.get(field)]
    missing_fields = [
        field for field in COMPUTER_TECHNICAL_FIELDS if after.get(field) in (None, '', [], {})
    ]
    changed_fields = {
        'self_scan': True,
        'ticket_id': ticket.pk,
        'technical': {field: after.get(field) for field in updated_fields},
    }
    audit_before = dict(before)
    audit_after = dict(after)
    if marca_modelo:
        changed_fields['asset'] = {field: despues for field, (_, despues) in marca_modelo.items()}
        for field, (antes, despues) in marca_modelo.items():
            audit_before[field], audit_after[field] = antes, despues
        updated_fields.extend(marca_modelo)
    if software:
        changed_fields['software'] = software
        audit_before['software_count'] = software_anterior
        audit_after['software'] = software
        if software['added_count'] or software['removed_count']:
            updated_fields.append('software')
    _create_version(asset, user, source='self_scan', changed_fields=changed_fields)
    write_audit(
        entity_type='asset',
        entity_id=asset.pk,
        action='self_capture',
        user=user,
        before=audit_before,
        after=audit_after,
        reason='Self-scan received' if ticket.purpose == 'self_scan' else 'Register scan received',
        request=request,
        capture_ticket=ticket,
    )
    return updated_fields, missing_fields


def _scan_result_detail(updated_fields):
    return ('Updated: ' + ', '.join(updated_fields) if updated_fields else 'No changes')[:300]


def self_scan_capture(token, payload, request=None):
    _require_self_scan_enabled()
    now = timezone.now()
    ticket, error = _consume_scan_ticket(token, now)
    if error:
        message = SELF_SCAN_TICKET_ERRORS[error]
        if ticket is not None:
            _self_scan_deny(ticket.user, ticket.asset, error, message, 401, request, ticket)
        raise SelfScanError(error, message, 401)
    values = _validate_self_scan(ticket, payload, request)
    with transaction.atomic():
        asset = Asset.objects.select_for_update().get(pk=ticket.asset_id)
        updated_fields, missing_fields = _apply_scan_detail(
            asset,
            values,
            payload,
            ticket.user,
            ticket,
            now,
            request,
        )
        ticket.result = 'captured'
        ticket.result_code = None
        ticket.result_detail = _scan_result_detail(updated_fields)
        ticket.save(update_fields=('result', 'result_code', 'result_detail'))
    return asset, {'updated_fields': updated_fields, 'missing_fields': missing_fields}


REGISTER_SCAN_ALLOWED_FIELDS = (CAPTURE_ALLOWED_FIELDS - {'asset_id'}) | {
    'is_virtual_machine',
    'device_type',
    'peripherals',
}
REGISTER_SCAN_DETAIL_FIELDS = COMPUTER_TECHNICAL_FIELDS + ('device_type', 'peripherals')
REGISTER_SCAN_MAX_ASSETS = 3
REGISTER_SCAN_ALERT_STATUSES = ('retired', 'discontinued', 'maintenance')
PERIPHERALS_MAX_ITEMS = 50
PERIPHERAL_KINDS = {'monitor', 'keyboard', 'mouse', 'dock', 'printer', 'webcam', 'headset', 'other'}
DEVICE_TYPES = {valor for valor, _ in COMPUTER_DEVICE_TYPE_CHOICES}


class _RegisterRejection(Exception):
    def __init__(self, code, message, status, after=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.after = after or {}


def _ticket_entity(ticket):
    if ticket.asset_id:
        return 'asset', ticket.asset_id
    return 'capture_ticket', ticket.pk


def _register_deny(user, ticket, code, message, status, request=None, after=None):
    entity_type, entity_id = _ticket_entity(ticket) if ticket else ('capture_ticket', '')
    write_audit(
        entity_type=entity_type,
        entity_id=entity_id,
        action='denied',
        user=user,
        after=dict(after or {}, code=code),
        reason=message[:250],
        request=request,
        capture_ticket=ticket,
    )
    raise SelfScanError(code, message, status)


def _reject_register_ticket(ticket, rejection, request=None):
    ticket.result = 'rejected'
    ticket.result_code = rejection.code
    ticket.result_detail = rejection.message[:300]
    ticket.pending_payload = {}
    ticket.save(update_fields=('result', 'result_code', 'result_detail', 'pending_payload'))
    _register_deny(
        ticket.user,
        ticket,
        rejection.code,
        rejection.message,
        rejection.status,
        request,
        rejection.after,
    )


def _capture_bool(value, field_name):
    if value is None:
        return False
    if not isinstance(value, bool):
        raise AssetValidationError(f'{field_name} must be true or false.')
    return value


def _capture_device_type(value):
    texto = _software_text(value, 20)
    if not texto:
        return None
    texto = texto.lower()
    return texto if texto in DEVICE_TYPES else 'other'


def _capture_peripherals(value):
    if value is None:
        return []
    if not isinstance(value, list):
        raise AssetValidationError('peripherals must be a list.')
    perifericos = []
    for entrada in value:
        if len(perifericos) >= PERIPHERALS_MAX_ITEMS:
            break
        if not isinstance(entrada, dict):
            continue
        nombre = _software_text(entrada.get('name'), 200)
        if not nombre:
            continue
        tipo = (_software_text(entrada.get('kind'), 20) or 'other').lower()
        perifericos.append({
            'kind': tipo if tipo in PERIPHERAL_KINDS else 'other',
            'name': nombre,
            'manufacturer': _software_text(entrada.get('manufacturer'), 120),
            'serial_number': _software_text(entrada.get('serial_number'), 120),
        })
    return perifericos


def _register_payload_values(payload):
    values = _capture_payload_values(payload, allowed=REGISTER_SCAN_ALLOWED_FIELDS)
    values['is_virtual_machine'] = _capture_bool(payload.get('is_virtual_machine'), 'is_virtual_machine')
    values['device_type'] = _capture_device_type(payload.get('device_type'))
    values['peripherals'] = _capture_peripherals(payload.get('peripherals'))
    return values


def _employee_name(employee):
    return f'{employee.first_name} {employee.last_name}'.strip()


def _scan_location(employee):
    location = employee.Location
    if location and location.is_active:
        return location
    return None


def _check_scan_limit(employee):
    asignados = AssetAssignment.objects.filter(
        employee=employee,
        returned_at__isnull=True,
        asset__category__kind__in=SELF_SCAN_KINDS,
    ).count()
    if asignados >= REGISTER_SCAN_MAX_ASSETS:
        raise _RegisterRejection(
            'asset_limit',
            f'You already have {REGISTER_SCAN_MAX_ASSETS} computers or tablets assigned. '
            'Return one or ask an administrator before scanning another.',
            403,
            {'assigned_count': asignados},
        )


def issue_register_ticket(user, ownership_confirmed=False, request=None):
    _require_self_scan_enabled()
    if not ownership_confirmed:
        _register_deny(
            user,
            None,
            'ownership_not_confirmed',
            'Confirm that this computer is company property before scanning.',
            400,
            request,
        )
    employee = permissions.get_employee(user)
    if not employee or not user.is_active:
        _register_deny(
            user,
            None,
            'no_employee',
            'Only active employees can register computers by scan.',
            403,
            request,
        )
    now = timezone.now()
    recent = CaptureTicket.objects.filter(user=user, created_at__gte=now - timedelta(hours=1)).count()
    if recent >= SELF_SCAN_TICKETS_PER_HOUR:
        _register_deny(
            user,
            None,
            'rate_limited',
            f'You can request up to {SELF_SCAN_TICKETS_PER_HOUR} scans per hour. Try again later.',
            429,
            request,
        )
    token = secrets.token_urlsafe(32)
    ticket = None
    with transaction.atomic():
        Employee.objects.select_for_update().filter(pk=employee.pk).first()
        open_tickets = CaptureTicket.objects.filter(
            user=user,
            purpose='register',
            result__in=('pending', 'awaiting_confirmation'),
        )
        open_tickets.filter(expires_at__lte=now).update(
            result='expired',
            result_code='ticket_expired',
            pending_payload={},
        )
        if not open_tickets.filter(expires_at__gt=now).exists():
            ticket = CaptureTicket.objects.create(
                user=user,
                purpose='register',
                token_hash=_hash_capture_token(token),
                expires_at=now + timedelta(minutes=SELF_SCAN_TICKET_MINUTES),
                created_ip=_request_meta(request).get('ip_address'),
            )
            write_audit(
                entity_type='capture_ticket',
                entity_id=ticket.pk,
                action='issue_scan_ticket',
                user=user,
                after={
                    'ticket_id': ticket.pk,
                    'purpose': 'register',
                    'expires_at': ticket.expires_at,
                    'ownership_confirmed': True,
                },
                reason='Register scan ticket issued',
                request=request,
                capture_ticket=ticket,
            )
    if ticket is None:
        _register_deny(
            user,
            None,
            'scan_in_progress',
            'A computer scan is already waiting. Run the file you downloaded, '
            'or cancel the scan in My Assets to request a new one.',
            409,
            request,
        )
    return ticket, token


def _validate_register_scan(ticket, payload):
    try:
        values = _register_payload_values(payload)
    except AssetValidationError as exc:
        raise _RegisterRejection(
            'invalid_payload',
            str(exc),
            400,
            {'payload_keys': sorted(payload) if isinstance(payload, dict) else []},
        )
    employee = permissions.get_employee(ticket.user)
    if not ticket.user.is_active or not employee:
        raise _RegisterRejection('no_employee', 'Only active employees can register computers by scan.', 403)
    if values['is_virtual_machine']:
        raise _RegisterRejection(
            'virtual_machine',
            'This scan comes from a virtual machine. Only physical company computers can be registered.',
            403,
        )
    detected_raw = (values['serial_number'] or '').strip()
    if _is_generic_serial(_normalize_serial(detected_raw)):
        raise _RegisterRejection(
            'serial_generic',
            f'This computer reports a generic serial number ({detected_raw or "empty"}) that does not '
            'identify it. Ask an administrator to register this computer.',
            403,
            {'serials': {'detected': detected_raw}},
        )
    return values, employee


def _assign_by_scan(asset, employee, user, now, request=None, reason='Assigned by scan'):
    assignment = AssetAssignment.objects.create(
        asset=asset,
        employee=employee,
        location=_scan_location(employee),
        assigned_at=now,
        assigned_by=user,
    )
    asset.status = 'assigned'
    asset.is_active = True
    asset.updated_by = user
    asset.save(update_fields=('status', 'is_active', 'updated_by', 'updated_at'))
    _create_movement(
        asset=asset,
        user=user,
        movement_type='exit',
        reason=f'Assigned by scan to {employee}',
        from_warehouse=asset.current_warehouse,
    )
    write_audit(
        entity_type='assignment',
        entity_id=assignment.pk,
        action='assign',
        user=user,
        after=_assignment_snapshot(assignment),
        reason=reason,
        request=request,
    )
    return assignment


def _create_scanned_asset(values, user, request=None):
    category = AssetCategory.objects.filter(code='COMPUTER', is_active=True).first()
    warehouse = Warehouse.objects.filter(is_central=True, is_active=True).order_by('id').first()
    if not category or not warehouse:
        raise _RegisterRejection(
            'not_configured',
            'Computers cannot be registered by scan right now. Ask an administrator.',
            503,
        )
    serial = values['serial_number'].strip()
    asset = Asset.objects.create(
        category=category,
        name=values['hostname'] or serial,
        brand=values['brand'],
        model=values['model'],
        serial_number=serial,
        inventory_number='',
        status='available',
        needs_review=True,
        current_warehouse=warehouse,
        created_by=user,
        updated_by=user,
    )
    _create_movement(
        asset,
        user,
        'entry',
        'Registered by scan',
        to_warehouse=warehouse,
    )
    write_audit(
        entity_type='asset',
        entity_id=asset.pk,
        action='create',
        user=user,
        after=_asset_snapshot(asset),
        reason='Registered by scan',
        request=request,
    )
    return asset


def _scan_alert(asset, before):
    if not before['is_active']:
        return 'inactive'
    if before['status'] in REGISTER_SCAN_ALERT_STATUSES:
        return before['status']
    return None


TRANSFER_DISPUTED_MESSAGE = (
    'This computer has an open transfer dispute. An asset administrator must resolve it before it can change hands.'
)


def _refuse_if_disputed(asset):
    if AssetTransfer.objects.filter(asset=asset, status='disputed').exists():
        raise _RegisterRejection('transfer_disputed', TRANSFER_DISPUTED_MESSAGE, 409, {'asset_id': asset.pk})


def _register_scan_decision(ticket, values, employee, payload, now, request=None):
    user = ticket.user
    serial = values['serial_number'].strip()
    asset = Asset.objects.select_for_update().select_related(
        'category',
        'current_warehouse',
    ).filter(serial_number__iexact=serial).first()
    info = {'alert': None, 'current_holder': None, 'updated_fields': [], 'missing_fields': []}
    if asset and asset.category.kind not in SELF_SCAN_KINDS:
        raise _RegisterRejection(
            'not_a_computer',
            f'The serial number {serial} belongs to an asset that is not a computer or tablet. '
            'Ask an administrator to check it.',
            403,
            {'asset_id': asset.pk},
        )
    current = None
    if asset:
        current = asset.assignments.select_for_update(of=('self',)).select_related(
            'employee',
        ).filter(returned_at__isnull=True).first()
    if current and current.employee_id == employee.pk:
        info['updated_fields'], info['missing_fields'] = _apply_scan_detail(
            asset, values, payload, user, ticket, now, request, REGISTER_SCAN_DETAIL_FIELDS,
        )
        ticket.asset = asset
        ticket.assignment = current
        return 'updated', asset, info
    if asset:
        _refuse_if_disputed(asset)
    _check_scan_limit(employee)
    if current:
        holder = _employee_name(current.employee)
        ticket.result = 'awaiting_confirmation'
        ticket.result_code = None
        ticket.result_detail = f'Assigned to {holder}. Waiting for transfer confirmation.'[:300]
        ticket.asset = asset
        ticket.assignment = current
        ticket.pending_payload = payload
        ticket.save(update_fields=(
            'result', 'result_code', 'result_detail', 'asset', 'assignment', 'pending_payload',
        ))
        write_audit(
            entity_type='asset',
            entity_id=asset.pk,
            action='update',
            user=user,
            after={
                'ticket_id': ticket.pk,
                'from_assignment_id': current.pk,
                'from_employee_id': current.employee_id,
                'awaiting_confirmation': True,
            },
            reason=f'Transfer from {holder} requested by scan; waiting for confirmation',
            request=request,
            capture_ticket=ticket,
        )
        info['current_holder'] = holder
        return 'awaiting_confirmation', asset, info
    if asset:
        outcome = 'assigned'
        before = _asset_snapshot(asset)
        info['alert'] = _scan_alert(asset, before)
    else:
        outcome = 'registered'
        asset = _create_scanned_asset(values, user, request)
    assignment = _assign_by_scan(asset, employee, user, now, request)
    if info['alert']:
        asset.scan_alert = info['alert']
        asset.save(update_fields=('scan_alert', 'updated_at'))
        write_audit(
            entity_type='asset',
            entity_id=asset.pk,
            action='scan_alert',
            user=user,
            before=before,
            after=_asset_snapshot(asset),
            reason=f'Asset with state "{info["alert"]}" assigned by scan to {employee}',
            request=request,
            capture_ticket=ticket,
        )
        notifications.scan_alert_to_managers(asset, info['alert'], employee, request)
    info['updated_fields'], info['missing_fields'] = _apply_scan_detail(
        asset, values, payload, user, ticket, now, request, REGISTER_SCAN_DETAIL_FIELDS,
    )
    ticket.asset = asset
    ticket.assignment = assignment
    return outcome, asset, info


def register_scan_capture(token, payload, request=None):
    _require_self_scan_enabled()
    now = timezone.now()
    ticket, error = _consume_scan_ticket(token, now, purpose='register')
    if error:
        message = SELF_SCAN_TICKET_ERRORS[error]
        if ticket is not None:
            _register_deny(ticket.user, ticket, error, message, 401, request)
        raise SelfScanError(error, message, 401)
    try:
        values, employee = _validate_register_scan(ticket, payload)
        with transaction.atomic():
            outcome, asset, info = _register_scan_decision(ticket, values, employee, payload, now, request)
            if outcome != 'awaiting_confirmation':
                ticket.result = 'captured'
                ticket.result_code = outcome
                ticket.result_detail = _scan_result_detail(info['updated_fields'])
                ticket.save(update_fields=('result', 'result_code', 'result_detail', 'asset', 'assignment'))
    except _RegisterRejection as rejection:
        ticket.refresh_from_db()
        _reject_register_ticket(ticket, rejection, request)
    except IntegrityError:
        ticket.refresh_from_db()
        _reject_register_ticket(
            ticket,
            _RegisterRejection(
                'scan_conflict',
                'This computer was registered by another scan at the same time. Scan it again.',
                409,
            ),
            request,
        )
    return outcome, asset, info


def _discard_expired_transfer(ticket):
    ticket.result = 'expired'
    ticket.result_code = 'ticket_expired'
    ticket.result_detail = 'The transfer confirmation expired. Scan the computer again.'
    ticket.pending_payload = {}
    ticket.save(update_fields=('result', 'result_code', 'result_detail', 'pending_payload'))


def _apply_transfer(ticket, user, now, request=None):
    asset = Asset.objects.select_for_update().select_related('current_warehouse').get(pk=ticket.asset_id)
    current = asset.assignments.select_for_update(of=('self',)).select_related(
        'employee',
        'location',
    ).filter(returned_at__isnull=True).first()
    if not current or current.pk != ticket.assignment_id:
        raise _RegisterRejection(
            'transfer_changed',
            'This computer changed hands while waiting for your confirmation. Scan it again.',
            409,
            {'asset_id': asset.pk},
        )
    _refuse_if_disputed(asset)
    employee = permissions.get_employee(user)
    if not employee or not user.is_active:
        raise _RegisterRejection('no_employee', 'Only active employees can register computers by scan.', 403)
    _check_scan_limit(employee)
    try:
        values = _register_payload_values(ticket.pending_payload)
    except AssetValidationError as exc:
        raise _RegisterRejection('invalid_payload', str(exc), 400)
    payload = ticket.pending_payload
    before = _assignment_snapshot(current)
    current.returned_at = now
    current.returned_by = user
    current.return_reason = f'Transferred by scan to {employee}'
    current.final_status = 'assigned'
    current.save()
    write_audit(
        entity_type='assignment',
        entity_id=current.pk,
        action='unassign',
        user=user,
        before=before,
        after=_assignment_snapshot(current),
        reason=f'Transferred by scan to {employee}',
        request=request,
    )
    nueva = AssetAssignment.objects.create(
        asset=asset,
        employee=employee,
        location=_scan_location(employee),
        assigned_at=now,
        assigned_by=user,
    )
    write_audit(
        entity_type='assignment',
        entity_id=nueva.pk,
        action='assign',
        user=user,
        after=_assignment_snapshot(nueva),
        reason=f'Transferred by scan from {current.employee}',
        request=request,
    )
    transfer = AssetTransfer.objects.create(
        asset=asset,
        from_assignment=current,
        to_assignment=nueva,
        ticket=ticket,
        transferred_at=now,
    )
    write_audit(
        entity_type='transfer',
        entity_id=transfer.pk,
        action='transfer',
        user=user,
        after={
            'asset_id': asset.pk,
            'from_assignment_id': current.pk,
            'from_employee_id': current.employee_id,
            'from_location_id': current.location_id,
            'to_assignment_id': nueva.pk,
            'to_employee_id': employee.pk,
            'to_location_id': nueva.location_id,
            'dispute_deadline': transfer.dispute_deadline(),
        },
        reason=f'Transferred by scan from {current.employee} to {employee}',
        request=request,
        capture_ticket=ticket,
    )
    notifications.transfer_to_previous_holder(transfer, request)
    updated_fields, _ = _apply_scan_detail(
        asset, values, payload, user, ticket, now, request, REGISTER_SCAN_DETAIL_FIELDS,
    )
    ticket.result = 'captured'
    ticket.result_code = 'transferred'
    ticket.result_detail = _scan_result_detail(updated_fields)
    ticket.assignment = nueva
    ticket.pending_payload = {}
    ticket.save(update_fields=('result', 'result_code', 'result_detail', 'assignment', 'pending_payload'))
    return transfer


def confirm_scan_transfer(user, ticket, request=None):
    _require_self_scan_enabled()
    if ticket.user_id != getattr(user, 'pk', None) or ticket.purpose != 'register':
        raise SelfScanError('not_found', 'Scan request not found.', 404)
    now = timezone.now()
    expired = False
    try:
        with transaction.atomic():
            locked = CaptureTicket.objects.select_for_update().get(pk=ticket.pk)
            if locked.result != 'awaiting_confirmation':
                raise SelfScanError('not_awaiting', 'This scan is not waiting for a transfer confirmation.', 409)
            if not locked.is_awaiting_confirmation(now):
                _discard_expired_transfer(locked)
                expired = True
            else:
                return _apply_transfer(locked, user, now, request)
    except _RegisterRejection as rejection:
        ticket.refresh_from_db()
        _reject_register_ticket(ticket, rejection, request)
    if expired:
        ticket.refresh_from_db()
        _register_deny(
            user,
            ticket,
            'ticket_expired',
            'The transfer confirmation expired. Scan the computer again.',
            409,
            request,
        )


def _transfer_snapshot(transfer):
    return {
        'status': transfer.status,
        'disputed_at': transfer.disputed_at,
        'disputed_by_id': transfer.disputed_by_id,
        'dispute_reason': transfer.dispute_reason,
    }


def dispute_transfer(user, transfer, reason, request=None):
    motivo = ' '.join(str(reason or '').split())
    if not motivo:
        raise AssetValidationError('Explain why you dispute this transfer.')
    if len(motivo) > 500:
        raise AssetValidationError('The reason must be 500 characters or fewer.')
    employee = permissions.get_employee(user)
    if not employee or not user.is_active or transfer.from_assignment.employee_id != employee.pk:
        _deny(
            user,
            'transfer',
            transfer.pk,
            'dispute_transfer',
            'Only the previous holder can dispute this transfer.',
            request=request,
        )
    now = timezone.now()
    with transaction.atomic():
        locked = AssetTransfer.objects.select_for_update().get(pk=transfer.pk)
        locked.to_assignment = AssetAssignment.objects.select_for_update(of=('self',)).get(
            pk=locked.to_assignment_id,
        )
        abierto = locked.can_be_disputed(now)
        if abierto:
            before = _transfer_snapshot(locked)
            locked.status = 'disputed'
            locked.disputed_at = now
            locked.disputed_by = user
            locked.dispute_reason = motivo
            locked.save(update_fields=('status', 'disputed_at', 'disputed_by', 'dispute_reason'))
            write_audit(
                entity_type='transfer',
                entity_id=locked.pk,
                action='dispute_transfer',
                user=user,
                before=before,
                after=dict(_transfer_snapshot(locked), asset_id=locked.asset_id),
                reason=motivo[:250],
                request=request,
            )
            notifications.dispute_to_managers(locked, request)
    if not abierto:
        codigo = 'dispute_closed'
        if locked.status != 'completed':
            mensaje = 'This transfer was already disputed or resolved.'
        elif locked.changed_hands():
            codigo = 'transfer_changed'
            mensaje = 'This computer changed hands after the transfer, so it can no longer be disputed.'
        else:
            mensaje = f'The {TRANSFER_DISPUTE_DAYS}-day window to dispute this transfer has ended.'
        write_audit(
            entity_type='transfer',
            entity_id=locked.pk,
            action='denied',
            user=user,
            after={'code': codigo, 'status': locked.status},
            reason=mensaje,
            request=request,
        )
        raise AssetValidationError(mensaje)
    return locked


TRANSFER_DECISIONS = {'confirm': 'confirmed', 'revert': 'reverted', 'close': 'closed'}


def _resolution_snapshot(transfer):
    return dict(
        _transfer_snapshot(transfer),
        resolved_at=transfer.resolved_at,
        resolved_by_id=transfer.resolved_by_id,
        resolution_note=transfer.resolution_note,
    )


class _ResolutionRefused(Exception):
    def __init__(self, code, message, status):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


TRANSFER_CHANGED_MESSAGE = 'This computer changed hands after the transfer. Close the dispute instead.'


def _still_with_new_holder(transfer):
    Asset.objects.select_for_update().get(pk=transfer.asset_id)
    actual = AssetAssignment.objects.select_for_update(of=('self',)).filter(
        asset_id=transfer.asset_id,
        returned_at__isnull=True,
    ).first()
    return bool(actual and actual.pk == transfer.to_assignment_id)


def _revert_transfer(transfer, user, now, request=None):
    asset = Asset.objects.select_for_update().get(pk=transfer.asset_id)
    current = asset.assignments.select_for_update(of=('self',)).select_related(
        'employee',
    ).filter(returned_at__isnull=True).first()
    if not current or current.pk != transfer.to_assignment_id:
        raise _ResolutionRefused(
            'transfer_changed',
            TRANSFER_CHANGED_MESSAGE,
            transfer.status,
        )
    anterior = transfer.from_assignment.employee
    if not anterior.is_active:
        raise _ResolutionRefused(
            'previous_holder_inactive',
            'The previous holder is no longer active. Reassign the computer manually.',
            transfer.status,
        )
    before = _assignment_snapshot(current)
    current.returned_at = now
    current.returned_by = user
    current.return_reason = 'Transfer reverted after a dispute'
    current.final_status = 'assigned'
    current.save()
    write_audit(
        entity_type='assignment',
        entity_id=current.pk,
        action='unassign',
        user=user,
        before=before,
        after=_assignment_snapshot(current),
        reason=f'Transfer reverted to {anterior}',
        request=request,
    )
    devuelta = AssetAssignment.objects.create(
        asset=asset,
        employee=anterior,
        location=transfer.from_assignment.location,
        assigned_at=now,
        assigned_by=user,
    )
    write_audit(
        entity_type='assignment',
        entity_id=devuelta.pk,
        action='assign',
        user=user,
        after=_assignment_snapshot(devuelta),
        reason=f'Transfer reverted from {current.employee}',
        request=request,
    )
    return devuelta


def _apply_resolution(transfer, user, decision, nota, now, request=None):
    locked = AssetTransfer.objects.select_for_update(of=('self',)).select_related(
        'asset',
        'from_assignment__employee',
        'from_assignment__location',
        'to_assignment__employee',
    ).get(pk=transfer.pk)
    if locked.status != 'disputed':
        raise _ResolutionRefused(
            'not_disputed',
            'This transfer is not waiting for a resolution.',
            locked.status,
        )
    before = _resolution_snapshot(locked)
    devuelta = None
    if decision == 'revert':
        devuelta = _revert_transfer(locked, user, now, request)
    elif decision == 'confirm' and not _still_with_new_holder(locked):
        raise _ResolutionRefused('transfer_changed', TRANSFER_CHANGED_MESSAGE, locked.status)
    elif decision == 'close' and _still_with_new_holder(locked):
        raise _ResolutionRefused(
            'transfer_not_changed',
            'The computer is still with the new holder. Confirm or revert the transfer.',
            locked.status,
        )
    locked.status = TRANSFER_DECISIONS[decision]
    locked.resolved_at = now
    locked.resolved_by = user
    locked.resolution_note = nota or None
    locked.save(update_fields=('status', 'resolved_at', 'resolved_by', 'resolution_note'))
    write_audit(
        entity_type='transfer',
        entity_id=locked.pk,
        action='resolve_transfer',
        user=user,
        before=before,
        after=dict(
            _resolution_snapshot(locked),
            asset_id=locked.asset_id,
            decision=decision,
            returned_assignment_id=devuelta.pk if devuelta else None,
        ),
        reason=nota[:250] or f'Transfer {locked.get_status_display().lower()}',
        request=request,
    )
    notifications.resolution_to_holders(locked, request)
    return locked


def resolve_transfer(user, transfer, decision, note='', request=None):
    if not permissions.can_manage_assets(user):
        _deny(
            user,
            'transfer',
            transfer.pk,
            'resolve_transfer',
            'Only asset administrators can resolve transfer disputes.',
            request=request,
        )
    if decision not in TRANSFER_DECISIONS:
        raise AssetValidationError('Choose how to resolve the transfer dispute.')
    nota = ' '.join(str(note or '').split())
    if len(nota) > 500:
        raise AssetValidationError('The note must be 500 characters or fewer.')
    now = timezone.now()
    try:
        with transaction.atomic():
            return _apply_resolution(transfer, user, decision, nota, now, request)
    except _ResolutionRefused as rechazo:
        write_audit(
            entity_type='transfer',
            entity_id=transfer.pk,
            action='denied',
            user=user,
            after={'code': rechazo.code, 'status': rechazo.status, 'decision': decision},
            reason=rechazo.message,
            request=request,
        )
        raise AssetValidationError(rechazo.message)


def clear_scan_alert(user, asset, request=None):
    _assert_manage_assets(user, request=request, entity_id=asset.pk)
    with transaction.atomic():
        locked = Asset.objects.select_for_update().select_related('category').get(pk=asset.pk)
        if not locked.scan_alert:
            raise AssetValidationError('This asset has no scan alert to review.')
        before = {'scan_alert': locked.scan_alert}
        locked.scan_alert = ''
        locked.updated_by = user
        locked.save(update_fields=('scan_alert', 'updated_by', 'updated_at'))
        write_audit(
            entity_type='asset',
            entity_id=locked.pk,
            action='review_scan_alert',
            user=user,
            before=before,
            after={'scan_alert': ''},
            reason=f'Scan alert "{before["scan_alert"]}" reviewed',
            request=request,
        )
    return locked


INVENTORY_CODE_MAX_NUMBER_LENGTH = 12


def _inventory_code_snapshot(configuracion):
    return {
        'enabled': configuracion.enabled,
        'prefix': configuracion.prefix,
        'number_length': configuracion.number_length,
        'next_number': configuracion.next_number,
    }


def _inventory_code_int(value, label, minimo, maximo=None):
    try:
        numero = int(value)
    except (TypeError, ValueError):
        raise AssetValidationError(f'{label} must be a whole number.')
    if numero < minimo or (maximo is not None and numero > maximo):
        rango = f'between {minimo} and {maximo}' if maximo is not None else f'{minimo} or more'
        raise AssetValidationError(f'{label} must be {rango}.')
    return numero


def update_inventory_code_settings(user, data, request=None):
    if not permissions.can_configure_inventory_code(user):
        _deny(
            user,
            'inventory_code_settings',
            1,
            'update',
            'Only a super admin can configure inventory codes.',
            request=request,
        )
    prefijo = (data.get('prefix') or '').strip()
    if len(prefijo) > 20:
        raise AssetValidationError('The prefix must be 20 characters or fewer.')
    largo = _inventory_code_int(
        data.get('number_length'), 'Number length', 1, INVENTORY_CODE_MAX_NUMBER_LENGTH
    )
    siguiente = _inventory_code_int(data.get('next_number'), 'Next number', 1)
    InventoryCodeSettings.load()
    with transaction.atomic():
        configuracion = InventoryCodeSettings.objects.select_for_update().get(pk=1)
        before = _inventory_code_snapshot(configuracion)
        configuracion.enabled = bool(data.get('enabled'))
        configuracion.prefix = prefijo
        configuracion.number_length = largo
        configuracion.next_number = siguiente
        if len(configuracion.format_code(siguiente)) > 80:
            raise AssetValidationError('The generated code would be longer than 80 characters.')
        configuracion.updated_by = user if getattr(user, 'is_authenticated', False) else None
        _clean(configuracion)
        configuracion.save()
        write_audit(
            entity_type='inventory_code_settings',
            entity_id=configuracion.pk,
            action='update',
            user=user,
            before=before,
            after=_inventory_code_snapshot(configuracion),
            reason='Inventory code settings updated',
            request=request,
        )
    return configuracion


def _next_free_inventory_code(configuracion):
    numero = configuracion.next_number
    codigo = configuracion.format_code(numero)
    while Asset.objects.filter(inventory_number=codigo).exists():
        numero += 1
        codigo = configuracion.format_code(numero)
    configuracion.next_number = numero + 1
    configuracion.save(update_fields=('next_number', 'updated_at'))
    return codigo


def assign_inventory_code(user, asset, code='', request=None):
    if not permissions.can_assign_inventory_code(user, asset):
        if permissions.is_manager(user) and not permissions.is_read_only(user):
            motivo = 'You can only assign inventory codes to assets assigned in your location.'
        else:
            motivo = 'You do not have permission to assign inventory codes.'
        _deny(user, 'asset', asset.pk, 'assign_inventory_code', motivo, request=request)
    digitado = (code or '').strip()
    InventoryCodeSettings.load()
    try:
        with transaction.atomic():
            locked = Asset.objects.select_for_update().select_related('category').get(pk=asset.pk)
            if locked.inventory_number:
                raise AssetValidationError('This asset already has an inventory number.')
            configuracion = InventoryCodeSettings.objects.select_for_update().get(pk=1)
            if configuracion.enabled:
                codigo = _next_free_inventory_code(configuracion)
            else:
                if not digitado:
                    raise AssetValidationError('Enter the inventory number.')
                if len(digitado) > 80:
                    raise AssetValidationError('The inventory number must be 80 characters or fewer.')
                if Asset.objects.filter(inventory_number=digitado).exclude(pk=locked.pk).exists():
                    raise AssetValidationError('Another asset already uses this inventory number.')
                codigo = digitado
            before = _asset_snapshot(locked)
            locked.inventory_number = codigo
            locked.needs_review = False
            locked.updated_by = user
            locked.save(update_fields=('inventory_number', 'needs_review', 'updated_by', 'updated_at'))
            after = _asset_snapshot(locked)
            _create_version(
                locked,
                user,
                source='manual',
                changed_fields={
                    campo: {'before': before[campo], 'after': after[campo]}
                    for campo in ('inventory_number', 'needs_review')
                    if before[campo] != after[campo]
                },
            )
            origen = 'generated' if configuracion.enabled else 'entered'
            write_audit(
                entity_type='asset',
                entity_id=locked.pk,
                action='assign_inventory_code',
                user=user,
                before=before,
                after=after,
                reason=f'Inventory number {codigo} assigned ({origen})',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'Another asset already uses this inventory number.')
    return locked


def set_assignment_location(user, assignment, location, request=None):
    if not permissions.can_manage_assets(user):
        _deny(
            user,
            'assignment',
            assignment.pk,
            'update',
            'Only asset administrators can complete a pending location.',
            request=request,
        )
    if not location or not location.is_active:
        raise AssetValidationError('Choose an active location.')
    with transaction.atomic():
        locked = AssetAssignment.objects.select_for_update().get(pk=assignment.pk)
        if locked.returned_at is not None:
            raise AssetValidationError('This assignment is no longer active.')
        if locked.location_id is not None:
            raise AssetValidationError('This assignment already has a location.')
        before = _assignment_snapshot(locked)
        locked.location = location
        locked.save(update_fields=('location',))
        write_audit(
            entity_type='assignment',
            entity_id=locked.pk,
            action='update',
            user=user,
            before=before,
            after=_assignment_snapshot(locked),
            reason=f'Pending location set to {location.name}',
            request=request,
        )
    return locked


def update_computer_detail(user, asset, data, request=None):
    _assert_manage_assets(user, request=request, entity_type='asset', entity_id=asset.pk)
    if asset.category.kind not in ('computer', 'tablet'):
        raise AssetValidationError('Technical sheets are only available for computers and tablets.')
    detail = ComputerAssetDetail.objects.filter(asset=asset).first()
    before = _computer_detail_snapshot(detail)
    created = detail is None
    if created:
        detail = ComputerAssetDetail(asset=asset, capture_source='manual')
    for field in COMPUTER_TECHNICAL_FIELDS:
        if field in data:
            setattr(detail, field, data[field])
    detail.updated_by = user if getattr(user, 'is_authenticated', False) else None
    _clean(detail)
    after = _computer_detail_snapshot(detail)
    changed = {
        field: after.get(field)
        for field in COMPUTER_TECHNICAL_FIELDS
        if before.get(field) != after.get(field)
    }
    with transaction.atomic():
        detail.save()
        if created or changed:
            _create_version(
                asset,
                user,
                source='manual',
                changed_fields={
                    'created': created,
                    'technical': changed,
                },
            )
            write_audit(
                entity_type='asset',
                entity_id=asset.pk,
                action='update',
                user=user,
                before=before,
                after=after,
                reason='Technical sheet updated',
                request=request,
            )
    return detail, changed


def _uniform_detail_snapshot(detail):
    if not detail:
        return {}
    return {
        'uniform_code': detail.uniform_code,
        'garment_type': detail.garment_type,
        'size': detail.size,
        'color': detail.color,
        'lot_code': detail.lot_code,
        'replaces_uniform_id': detail.replaces_uniform_id,
        'notes': detail.notes,
    }


def _vehicle_detail_snapshot(detail):
    if not detail:
        return {}
    return {
        'license_plate': detail.license_plate,
        'vin': detail.vin,
        'year': detail.year,
        'color': detail.color,
        'vehicle_type': detail.vehicle_type,
        'mileage': detail.mileage,
        'soat_number': detail.soat_number,
        'soat_expiry': detail.soat_expiry,
        'technomechanical_number': detail.technomechanical_number,
        'technomechanical_expiry': detail.technomechanical_expiry,
        'insurance_number': detail.insurance_number,
        'insurance_expiry': detail.insurance_expiry,
    }


def _vehicle_cost_fields():
    return ('acquisition_cost', 'purchase_date', 'supplier', 'replacement_cost')


def _validate_vehicle_cost_permission(user, data, request=None):
    if any(data.get(field) not in (None, '') for field in _vehicle_cost_fields()) and not permissions.can_view_cost(user):
        _deny(
            user,
            'cost',
            'vehicle',
            'cost_change',
            'You do not have permission to set asset costs.',
            request=request,
        )


def create_uniform_unit(user, data, request=None):
    _assert_manage_assets(user, request=request, entity_type='asset', entity_id='uniform')
    category = data.get('category')
    current_warehouse = data.get('current_warehouse')
    _validate_category(category)
    if category.kind != 'uniform':
        raise AssetValidationError('Select a uniform category.')
    _validate_warehouse(current_warehouse)
    if not current_warehouse.is_central:
        raise AssetValidationError('New uniform units must be placed in the central warehouse.')
    serial_number = (data.get('serial_number') or '').strip()
    inventory_number = (data.get('inventory_number') or '').strip()
    _validate_required_identifiers(category, serial_number, inventory_number)
    _validate_vehicle_cost_permission(user, data, request=request)

    uniform_code = (data.get('uniform_code') or '').strip()
    garment_type = (data.get('garment_type') or '').strip()
    size = (data.get('size') or '').strip()
    lot_code = (data.get('lot_code') or '').strip()
    if not uniform_code:
        raise AssetValidationError('Uniform code is required.')
    if not garment_type:
        raise AssetValidationError('Garment type is required.')
    if not size:
        raise AssetValidationError('Size is required.')
    if not lot_code:
        raise AssetValidationError('Lot code is required.')

    name = (data.get('name') or '').strip() or f'{garment_type} {size}'.strip()
    asset = Asset(
        category=category,
        name=name,
        description=data.get('description'),
        brand=data.get('brand'),
        model=data.get('model'),
        serial_number=serial_number,
        inventory_number=inventory_number,
        status='available',
        current_warehouse=current_warehouse,
        acquisition_cost=data.get('acquisition_cost'),
        purchase_date=data.get('purchase_date'),
        supplier=data.get('supplier'),
        replacement_cost=data.get('replacement_cost'),
        created_by=user if getattr(user, 'is_authenticated', False) else None,
        updated_by=user if getattr(user, 'is_authenticated', False) else None,
    )
    if asset.acquisition_cost is not None or asset.replacement_cost is not None:
        asset.cost_updated_at = timezone.now()
        asset.cost_updated_by = user if getattr(user, 'is_authenticated', False) else None
    detail = UniformDetail(
        uniform_code=uniform_code,
        garment_type=garment_type,
        size=size,
        color=data.get('color'),
        lot_code=lot_code,
        notes=data.get('notes'),
    )
    _clean(asset)
    try:
        with transaction.atomic():
            asset.save()
            detail.asset = asset
            _clean(detail)
            detail.save()
            _create_movement(
                asset=asset,
                user=user,
                movement_type='entry',
                reason='Initial uniform entry',
                to_warehouse=current_warehouse,
            )
            _create_version(
                asset,
                user,
                source='manual',
                changed_fields={'created': True, 'uniform': _uniform_detail_snapshot(detail)},
            )
            write_audit(
                entity_type='asset',
                entity_id=asset.pk,
                action='create',
                user=user,
                after=_asset_snapshot(asset),
                reason='Uniform unit created',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(
            exc,
            'Uniform code, serial number and inventory number must be unique.',
        )
    return asset


def replace_uniform(
    user,
    assignment,
    new_asset,
    reason,
    assigned_at=None,
    observations=None,
    request=None,
):
    _assert_assign_assets(user, request=request, entity_type='asset', entity_id=new_asset.pk)
    if not reason or not reason.strip():
        raise AssetValidationError('A replacement reason is required.')
    if assignment.returned_at:
        raise AssetValidationError('This uniform assignment is already closed.')
    old_asset = assignment.asset
    if old_asset.pk == new_asset.pk:
        raise AssetValidationError('Select a different uniform unit for the replacement.')
    if old_asset.category.kind != 'uniform' or new_asset.category.kind != 'uniform':
        raise AssetValidationError('Both assets must be uniform units.')
    old_detail = UniformDetail.objects.filter(asset=old_asset).first()
    new_detail = UniformDetail.objects.filter(asset=new_asset).first()
    if not old_detail or not new_detail:
        raise AssetValidationError('Both uniform assets must have a uniform detail.')
    if not assignment.employee.is_active:
        raise AssetValidationError('The employee must be active.')
    if not assignment.location or not assignment.location.is_active:
        raise AssetValidationError('Select an active assignment location.')

    now = assigned_at or timezone.now()
    try:
        with transaction.atomic():
            return_assignment(
                user,
                assignment,
                reason.strip(),
                returned_at=now,
                final_status='available',
                destination_warehouse=old_asset.current_warehouse,
                request=request,
            )
            new_assignment = assign_asset(
                user,
                new_asset,
                assignment.employee,
                location=assignment.location,
                assigned_at=now,
                observations=observations or f'Replacement for {old_detail.uniform_code}',
                request=request,
            )
            new_detail.replaces_uniform = old_detail
            new_detail.save(update_fields=('replaces_uniform', 'updated_at'))
            new_asset = Asset.objects.select_related('category', 'current_warehouse').get(
                pk=new_asset.pk,
            )
            _create_version(
                new_asset,
                user,
                source='manual',
                changed_fields={
                    'replacement': {
                        'from': old_detail.uniform_code,
                        'to': new_detail.uniform_code,
                    },
                },
            )
            write_audit(
                entity_type='asset',
                entity_id=new_asset.pk,
                action='replacement',
                user=user,
                before=_uniform_detail_snapshot(old_detail),
                after=_uniform_detail_snapshot(new_detail),
                reason=reason.strip(),
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'The uniform could not be replaced.')
    return new_assignment


def create_vehicle(user, data, request=None):
    _assert_manage_assets(user, request=request, entity_type='asset', entity_id='vehicle')
    category = data.get('category')
    current_warehouse = data.get('current_warehouse')
    _validate_category(category)
    if category.kind != 'vehicle':
        raise AssetValidationError('Select a vehicle category.')
    _validate_warehouse(current_warehouse)
    if not current_warehouse.is_central:
        raise AssetValidationError('New vehicles must be placed in the central warehouse.')
    serial_number = (data.get('serial_number') or '').strip()
    inventory_number = (data.get('inventory_number') or '').strip()
    _validate_required_identifiers(category, serial_number, inventory_number)
    _validate_vehicle_cost_permission(user, data, request=request)

    license_plate = (data.get('license_plate') or '').strip().upper()
    vin = (data.get('vin') or '').strip().upper()
    if not license_plate:
        raise AssetValidationError('License plate is required.')
    if not vin:
        raise AssetValidationError('VIN is required.')
    mileage = data.get('mileage')
    mileage = 0 if mileage in (None, '') else int(mileage)
    if mileage < 0:
        raise AssetValidationError('Mileage cannot be negative.')

    name = (data.get('name') or '').strip() or f'{license_plate} {vin}'.strip()
    asset = Asset(
        category=category,
        name=name,
        description=data.get('description'),
        brand=data.get('brand'),
        model=data.get('model'),
        serial_number=serial_number,
        inventory_number=inventory_number,
        status='available',
        current_warehouse=current_warehouse,
        acquisition_cost=data.get('acquisition_cost'),
        purchase_date=data.get('purchase_date'),
        supplier=data.get('supplier'),
        replacement_cost=data.get('replacement_cost'),
        created_by=user if getattr(user, 'is_authenticated', False) else None,
        updated_by=user if getattr(user, 'is_authenticated', False) else None,
    )
    if asset.acquisition_cost is not None or asset.replacement_cost is not None:
        asset.cost_updated_at = timezone.now()
        asset.cost_updated_by = user if getattr(user, 'is_authenticated', False) else None
    detail = VehicleDetail(
        license_plate=license_plate,
        vin=vin,
        year=data.get('year'),
        color=data.get('color'),
        vehicle_type=data.get('vehicle_type'),
        mileage=mileage,
        soat_number=data.get('soat_number'),
        soat_expiry=data.get('soat_expiry'),
        technomechanical_number=data.get('technomechanical_number'),
        technomechanical_expiry=data.get('technomechanical_expiry'),
        insurance_number=data.get('insurance_number'),
        insurance_expiry=data.get('insurance_expiry'),
        updated_by=user if getattr(user, 'is_authenticated', False) else None,
    )
    _clean(asset)
    try:
        with transaction.atomic():
            asset.save()
            detail.asset = asset
            _clean(detail)
            detail.save()
            _create_movement(
                asset=asset,
                user=user,
                movement_type='entry',
                reason='Initial vehicle entry',
                to_warehouse=current_warehouse,
            )
            _create_version(
                asset,
                user,
                source='manual',
                changed_fields={'created': True, 'vehicle': _vehicle_detail_snapshot(detail)},
            )
            write_audit(
                entity_type='asset',
                entity_id=asset.pk,
                action='create',
                user=user,
                after=_asset_snapshot(asset),
                reason='Vehicle created',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(
            exc,
            'License plate, VIN, serial number and inventory number must be unique.',
        )
    return asset


def update_vehicle(user, asset, data, request=None):
    _assert_manage_assets(user, request=request, entity_type='asset', entity_id=asset.pk)
    if asset.category.kind != 'vehicle':
        raise AssetValidationError('Vehicle sheets are only available for vehicles.')
    detail = VehicleDetail.objects.filter(asset=asset).first()
    if not detail:
        raise AssetValidationError('The vehicle detail does not exist.')
    before = _vehicle_detail_snapshot(detail)
    mileage = data.get('mileage', detail.mileage)
    mileage = detail.mileage if mileage in (None, '') else int(mileage)
    if mileage < detail.mileage:
        raise AssetValidationError('Mileage cannot be lower than the current mileage.')
    for field in (
        'license_plate',
        'vin',
        'year',
        'color',
        'vehicle_type',
        'soat_number',
        'soat_expiry',
        'technomechanical_number',
        'technomechanical_expiry',
        'insurance_number',
        'insurance_expiry',
    ):
        if field in data:
            setattr(detail, field, data[field])
    detail.license_plate = (detail.license_plate or '').strip().upper()
    detail.vin = (detail.vin or '').strip().upper()
    detail.mileage = mileage
    detail.updated_by = user if getattr(user, 'is_authenticated', False) else None
    _clean(detail)
    after = _vehicle_detail_snapshot(detail)
    changed = {
        field: after.get(field)
        for field in after
        if before.get(field) != after.get(field)
    }
    try:
        with transaction.atomic():
            detail.save()
            if changed:
                _create_version(
                    asset,
                    user,
                    source='manual',
                    changed_fields={'vehicle': changed},
                )
                write_audit(
                    entity_type='asset',
                    entity_id=asset.pk,
                    action='update',
                    user=user,
                    before=before,
                    after=after,
                    reason='Vehicle sheet updated',
                    request=request,
                )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'License plate and VIN must be unique.')
    return detail, changed


def assign_vehicle(
    user,
    asset,
    employee,
    location,
    initial_mileage=None,
    assigned_at=None,
    observations=None,
    request=None,
):
    _assert_assign_assets(user, request=request, entity_type='asset', entity_id=asset.pk)
    detail = VehicleDetail.objects.filter(asset=asset).first()
    if not detail:
        raise AssetValidationError('The vehicle detail does not exist.')
    mileage = detail.mileage if initial_mileage in (None, '') else int(initial_mileage)
    if mileage < detail.mileage:
        raise AssetValidationError('Initial mileage cannot be lower than the current mileage.')
    with transaction.atomic():
        assignment = assign_asset(
            user,
            asset,
            employee,
            location=location,
            assigned_at=assigned_at,
            observations=observations,
            request=request,
        )
        detail = VehicleDetail.objects.select_for_update().get(pk=detail.pk)
        before = _vehicle_detail_snapshot(detail)
        detail.mileage = mileage
        detail.updated_by = user if getattr(user, 'is_authenticated', False) else None
        detail.save()
        fresh_asset = Asset.objects.select_related('category', 'current_warehouse').get(
            pk=asset.pk,
        )
        _create_version(
            fresh_asset,
            user,
            source='manual',
            changed_fields={
                'mileage': {'before': before.get('mileage'), 'after': mileage},
                'initial_assignment_mileage': mileage,
            },
        )
        write_audit(
            entity_type='asset',
            entity_id=fresh_asset.pk,
            action='update',
            user=user,
            before=before,
            after=_vehicle_detail_snapshot(detail),
            reason=f'Vehicle assigned with initial mileage {mileage}',
            request=request,
        )
    return assignment


def return_vehicle(
    user,
    assignment,
    reason,
    final_mileage,
    returned_at=None,
    final_status='available',
    destination_warehouse=None,
    request=None,
):
    detail = VehicleDetail.objects.filter(asset=assignment.asset).first()
    if not detail:
        raise AssetValidationError('The vehicle detail does not exist.')
    final_mileage = detail.mileage if final_mileage in (None, '') else int(final_mileage)
    if final_mileage < detail.mileage:
        raise AssetValidationError('Final mileage cannot be lower than the current mileage.')
    with transaction.atomic():
        assignment = return_assignment(
            user,
            assignment,
            reason,
            returned_at=returned_at,
            final_status=final_status,
            destination_warehouse=destination_warehouse,
            request=request,
        )
        detail = VehicleDetail.objects.select_for_update().get(pk=detail.pk)
        before = _vehicle_detail_snapshot(detail)
        detail.mileage = final_mileage
        detail.updated_by = user if getattr(user, 'is_authenticated', False) else None
        detail.save()
        fresh_asset = Asset.objects.select_related('category', 'current_warehouse').get(
            pk=assignment.asset_id,
        )
        _create_version(
            fresh_asset,
            user,
            source='manual',
            changed_fields={
                'mileage': {'before': before.get('mileage'), 'after': final_mileage},
                'final_assignment_mileage': final_mileage,
            },
        )
        write_audit(
            entity_type='asset',
            entity_id=fresh_asset.pk,
            action='update',
            user=user,
            before=before,
            after=_vehicle_detail_snapshot(detail),
            reason=f'Vehicle returned with final mileage {final_mileage}',
            request=request,
        )
    return assignment


def _provider_snapshot(provider):
    return {
        'code': provider.code,
        'name': provider.name,
        'tax_id': provider.tax_id,
        'vendor_id': provider.vendor_id,
        'subcontractor_id': provider.subcontractor_id,
        'contact_name': provider.contact_name,
        'phone': provider.phone,
        'email': provider.email,
        'is_active': provider.is_active,
    }


def _consumable_material_snapshot(material):
    return {
        'code': material.code,
        'name': material.name,
        'unit_of_measure': material.unit_of_measure,
        'ownership': material.ownership,
        'minimum_stock': material.minimum_stock,
        'is_active': material.is_active,
    }


def _consumable_lot_snapshot(lot):
    if not lot:
        return {}
    return {
        'material_id': lot.material_id,
        'material_code': lot.material.code,
        'lot_code': lot.lot_code,
        'warehouse_id': lot.warehouse_id,
        'provider_id': lot.provider_id,
        'project_id': lot.project_id,
        'quantity_received': lot.quantity_received,
        'quantity_on_hand': lot.quantity_on_hand,
        'unit_cost': lot.unit_cost,
        'received_date': lot.received_date,
        'is_active': lot.is_active,
    }


def _positive_decimal(value, label='Quantity'):
    try:
        quantity = Decimal(str(value))
    except Exception:
        raise AssetValidationError(f'{label} must be a valid number.')
    if quantity <= 0:
        raise AssetValidationError(f'{label} must be greater than zero.')
    return quantity


def _consumable_date(value):
    return value or timezone.localdate()


def _assert_manage_consumable_catalog(user, entity_type='consumable', entity_id=''):
    if not permissions.can_manage_catalog(user):
        _deny(
            user,
            entity_type,
            entity_id or 'permission',
            'denied',
            'You do not have permission to manage consumable catalogs.',
        )


def _assert_operate_consumables(user, entity_type='consumable', entity_id=''):
    if not permissions.can_operate_consumables(user):
        _deny(
            user,
            entity_type,
            entity_id or 'permission',
            'denied',
            'You do not have permission to operate consumable stock.',
        )


def _validate_consumable_employee(user, employee, lot, request=None):
    if not employee or not permissions.is_manager(user):
        return
    actor = permissions.get_employee(user)
    if not actor or not _employee_can_use_location(employee, actor.Location):
        _deny(
            user,
            'consumable',
            lot.pk,
            'denied',
            'Managers can only record consumables for employees of their location.',
            request=request,
        )


def _validate_consumable_project(user, project, lot=None, required=False):
    if required and not project:
        raise AssetValidationError('Select a project for this consumable operation.')
    if not permissions.is_manager(user):
        return
    employee = permissions.get_employee(user)
    target_location_id = None
    if project and project.Location_id:
        target_location_id = project.Location_id
    elif lot and lot.project_id and lot.project.Location_id:
        target_location_id = lot.project.Location_id
    if (
        not employee
        or not employee.Location_id
        or not target_location_id
        or employee.Location_id != target_location_id
    ):
        _deny(
            user,
            'consumable',
            lot.pk if lot else 'project',
            'denied',
            'Managers can only operate consumables within their exact location.',
        )


def create_provider(user, data, request=None):
    _assert_manage_consumable_catalog(user, entity_type='provider', entity_id='provider')
    provider = Provider(
        code=(data.get('code') or '').strip(),
        name=(data.get('name') or '').strip(),
        tax_id=(data.get('tax_id') or '').strip() or None,
        vendor=data.get('vendor'),
        subcontractor=data.get('subcontractor'),
        contact_name=(data.get('contact_name') or '').strip() or None,
        phone=(data.get('phone') or '').strip() or None,
        email=(data.get('email') or '').strip() or None,
        is_active=data.get('is_active', True),
    )
    _clean(provider)
    try:
        with transaction.atomic():
            provider.save()
            write_audit(
                entity_type='provider',
                entity_id=provider.pk,
                action='create',
                user=user,
                after=_provider_snapshot(provider),
                reason='Provider created',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'Provider code must be unique.')
    return provider


def update_provider(user, provider, data, request=None):
    _assert_manage_consumable_catalog(user, entity_type='provider', entity_id=provider.pk)
    before = _provider_snapshot(provider)
    for field in (
        'code',
        'name',
        'tax_id',
        'vendor',
        'subcontractor',
        'contact_name',
        'phone',
        'email',
        'is_active',
    ):
        if field in data:
            setattr(provider, field, data[field])
    _clean(provider)
    try:
        with transaction.atomic():
            provider.save()
            write_audit(
                entity_type='provider',
                entity_id=provider.pk,
                action='update',
                user=user,
                before=before,
                after=_provider_snapshot(provider),
                reason='Provider updated',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'Provider code must be unique.')
    return provider


def toggle_provider(user, provider, request=None):
    _assert_manage_consumable_catalog(user, entity_type='provider', entity_id=provider.pk)
    before = _provider_snapshot(provider)
    provider.is_active = not provider.is_active
    provider.save(update_fields=('is_active', 'updated_at'))
    write_audit(
        entity_type='provider',
        entity_id=provider.pk,
        action='update',
        user=user,
        before=before,
        after=_provider_snapshot(provider),
        reason='Provider status toggled',
        request=request,
    )
    return provider


def create_consumable_material(user, data, request=None):
    _assert_manage_consumable_catalog(user, entity_id='material')
    material = ConsumableMaterial(
        code=(data.get('code') or '').strip(),
        name=(data.get('name') or '').strip(),
        description=data.get('description'),
        unit_of_measure=(data.get('unit_of_measure') or '').strip(),
        ownership=data.get('ownership', 'company'),
        minimum_stock=data.get('minimum_stock', 0),
        is_active=data.get('is_active', True),
    )
    _clean(material)
    try:
        with transaction.atomic():
            material.save()
            write_audit(
                entity_type='consumable',
                entity_id=material.pk,
                action='create',
                user=user,
                after=_consumable_material_snapshot(material),
                reason='Consumable material created',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'Material code must be unique.')
    return material


def update_consumable_material(user, material, data, request=None):
    _assert_manage_consumable_catalog(user, entity_id=material.pk)
    before = _consumable_material_snapshot(material)
    for field in (
        'code',
        'name',
        'description',
        'unit_of_measure',
        'ownership',
        'minimum_stock',
        'is_active',
    ):
        if field in data:
            setattr(material, field, data[field])
    _clean(material)
    try:
        with transaction.atomic():
            material.save()
            write_audit(
                entity_type='consumable',
                entity_id=material.pk,
                action='update',
                user=user,
                before=before,
                after=_consumable_material_snapshot(material),
                reason='Consumable material updated',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'Material code must be unique.')
    return material


def toggle_consumable_material(user, material, request=None):
    _assert_manage_consumable_catalog(user, entity_id=material.pk)
    before = _consumable_material_snapshot(material)
    material.is_active = not material.is_active
    material.save(update_fields=('is_active', 'updated_at'))
    write_audit(
        entity_type='consumable',
        entity_id=material.pk,
        action='update',
        user=user,
        before=before,
        after=_consumable_material_snapshot(material),
        reason='Consumable material status toggled',
        request=request,
    )
    return material


def receive_consumable(user, data, request=None):
    _assert_operate_consumables(user)
    material = data.get('material')
    provider = data.get('provider')
    warehouse = data.get('warehouse')
    project = data.get('project')
    if not material or not material.is_active:
        raise AssetValidationError('Select an active consumable material.')
    if not provider or not provider.is_active:
        raise AssetValidationError('Select an active provider.')
    _validate_warehouse(warehouse)
    _validate_consumable_project(
        user,
        project,
        required=permissions.is_manager(user),
    )
    quantity = _positive_decimal(data.get('quantity'))
    lot_code = (data.get('lot_code') or '').strip()
    if not lot_code:
        raise AssetValidationError('Lot code is required.')
    received_date = _consumable_date(data.get('received_date'))
    unit_cost = data.get('unit_cost')
    if unit_cost in ('', None):
        unit_cost = None
    if unit_cost is not None and not permissions.can_view_cost(user):
        _deny(
            user,
            'cost',
            'consumable',
            'cost_change',
            'You do not have permission to set consumable costs.',
            request=request,
        )
    try:
        with transaction.atomic():
            lot = (
                ConsumableLot.objects.select_for_update(of=('self',))
                .select_related('material', 'warehouse', 'provider', 'project')
                .filter(
                    material=material,
                    lot_code=lot_code,
                    warehouse=warehouse,
                    provider=provider,
                )
                .first()
            )
            created = lot is None
            if lot:
                if not lot.is_active:
                    raise AssetValidationError('This consumable lot is inactive.')
                if lot.project_id and project and lot.project_id != project.pk:
                    raise AssetValidationError(
                        'This lot already belongs to a different project.'
                    )
                before = _consumable_lot_snapshot(lot)
                lot.quantity_received += quantity
                lot.quantity_on_hand += quantity
                if lot.project_id is None and project:
                    lot.project = project
                if unit_cost is not None:
                    lot.unit_cost = unit_cost
                lot.save()
            else:
                before = {}
                lot = ConsumableLot(
                    material=material,
                    lot_code=lot_code,
                    warehouse=warehouse,
                    provider=provider,
                    project=project,
                    quantity_received=quantity,
                    quantity_on_hand=quantity,
                    unit_cost=unit_cost,
                    received_date=received_date,
                    is_active=True,
                )
                _clean(lot)
                lot.save()
            movement = ConsumableMovement(
                material=material,
                lot=lot,
                movement_type='receipt',
                direction='increase',
                quantity=quantity,
                movement_date=received_date,
                project=project or lot.project,
                provider=provider,
                notes=data.get('notes'),
                created_by=user if getattr(user, 'is_authenticated', False) else None,
            )
            _clean(movement)
            movement.save()
            write_audit(
                entity_type='consumable',
                entity_id=lot.pk,
                action='create' if created else 'update',
                user=user,
                before=before,
                after=_consumable_lot_snapshot(lot),
                reason=f'Receipt of {quantity} {material.unit_of_measure}',
                request=request,
            )
    except IntegrityError as exc:
        _handle_integrity_error(exc, 'This consumable lot already exists.')
    return lot


def consume_consumable(
    user,
    lot,
    quantity,
    project,
    employee,
    movement_date=None,
    notes=None,
    request=None,
):
    _assert_operate_consumables(user, entity_id=lot.pk)
    quantity = _positive_decimal(quantity)
    if not lot.is_active or not lot.material.is_active:
        raise AssetValidationError('This consumable lot is inactive.')
    project = project or lot.project
    if not project:
        raise AssetValidationError('Consumption requires a project.')
    if lot.project_id and project.pk != lot.project_id:
        raise AssetValidationError('Consumption must use the project assigned to the lot.')
    if not employee or not employee.is_active:
        raise AssetValidationError('Select an active responsible employee.')
    _validate_consumable_project(user, project, lot=lot)
    _validate_consumable_employee(user, employee, lot, request=request)
    with transaction.atomic():
        lot = (
            ConsumableLot.objects.select_for_update(of=('self',))
            .select_related('material', 'project')
            .get(pk=lot.pk)
        )
        before = _consumable_lot_snapshot(lot)
        if quantity > lot.quantity_on_hand:
            raise AssetValidationError('Consumption cannot exceed the available stock.')
        lot.quantity_on_hand -= quantity
        lot.save(update_fields=('quantity_on_hand', 'updated_at'))
        movement = ConsumableMovement(
            material=lot.material,
            lot=lot,
            movement_type='consumption',
            direction='decrease',
            quantity=quantity,
            movement_date=_consumable_date(movement_date),
            employee=employee,
            project=project,
            provider=lot.provider,
            notes=notes,
            created_by=user if getattr(user, 'is_authenticated', False) else None,
        )
        _clean(movement)
        movement.save()
        write_audit(
            entity_type='consumable',
            entity_id=lot.pk,
            action='update',
            user=user,
            before=before,
            after=_consumable_lot_snapshot(lot),
            reason=f'Consumption of {quantity} {lot.material.unit_of_measure}',
            request=request,
        )
    return movement


def _returnable_quantity(lot, project):
    movements = lot.movements.all()
    if project:
        movements = movements.filter(project=project)
    totals = movements.aggregate(
        consumed=Sum('quantity', filter=Q(movement_type='consumption')),
        returned=Sum('quantity', filter=Q(movement_type='return')),
    )
    returnable = (totals['consumed'] or Decimal('0')) - (totals['returned'] or Decimal('0'))
    return max(returnable, Decimal('0'))


def return_consumable(
    user,
    lot,
    quantity,
    project=None,
    employee=None,
    movement_date=None,
    notes=None,
    request=None,
):
    _assert_operate_consumables(user, entity_id=lot.pk)
    quantity = _positive_decimal(quantity)
    project = project or lot.project
    _validate_consumable_project(user, project, lot=lot)
    _validate_consumable_employee(user, employee, lot, request=request)
    with transaction.atomic():
        lot = (
            ConsumableLot.objects.select_for_update(of=('self',))
            .select_related('material', 'project')
            .get(pk=lot.pk)
        )
        if not lot.is_active or not lot.material.is_active:
            raise AssetValidationError('This consumable lot is inactive.')
        returnable = _returnable_quantity(lot, project)
        if not returnable:
            raise AssetValidationError(
                'There is no consumed quantity left to return from this lot for this project.'
            )
        if quantity > returnable:
            raise AssetValidationError(
                f'You can return at most {returnable} {lot.material.unit_of_measure} '
                'consumed from this lot for this project.'
            )
        before = _consumable_lot_snapshot(lot)
        lot.quantity_on_hand += quantity
        lot.save(update_fields=('quantity_on_hand', 'updated_at'))
        movement = ConsumableMovement(
            material=lot.material,
            lot=lot,
            movement_type='return',
            direction='increase',
            quantity=quantity,
            movement_date=_consumable_date(movement_date),
            employee=employee if employee and employee.is_active else None,
            project=project,
            provider=lot.provider,
            notes=notes,
            created_by=user if getattr(user, 'is_authenticated', False) else None,
        )
        _clean(movement)
        movement.save()
        write_audit(
            entity_type='consumable',
            entity_id=lot.pk,
            action='update',
            user=user,
            before=before,
            after=_consumable_lot_snapshot(lot),
            reason=f'Return of {quantity} {lot.material.unit_of_measure}',
            request=request,
        )
    return movement


def adjust_consumable(
    user,
    lot,
    quantity,
    direction,
    reason,
    movement_date=None,
    notes=None,
    request=None,
):
    _assert_operate_consumables(user, entity_id=lot.pk)
    quantity = _positive_decimal(quantity)
    if direction not in ('increase', 'decrease'):
        raise AssetValidationError('Select a valid adjustment direction.')
    if not reason or not reason.strip():
        raise AssetValidationError('An adjustment reason is required.')
    _validate_consumable_project(user, lot.project, lot=lot)
    with transaction.atomic():
        lot = (
            ConsumableLot.objects.select_for_update(of=('self',))
            .select_related('material', 'project')
            .get(pk=lot.pk)
        )
        if not lot.is_active or not lot.material.is_active:
            raise AssetValidationError('This consumable lot is inactive.')
        before = _consumable_lot_snapshot(lot)
        if direction == 'decrease':
            if quantity > lot.quantity_on_hand:
                raise AssetValidationError('Adjustment cannot exceed the available stock.')
            lot.quantity_on_hand -= quantity
        else:
            lot.quantity_on_hand += quantity
        lot.save(update_fields=('quantity_on_hand', 'updated_at'))
        movement = ConsumableMovement(
            material=lot.material,
            lot=lot,
            movement_type='adjustment',
            direction=direction,
            quantity=quantity,
            movement_date=_consumable_date(movement_date),
            project=lot.project,
            provider=lot.provider,
            notes=notes or f'{direction.title()}: {reason.strip()}',
            created_by=user if getattr(user, 'is_authenticated', False) else None,
        )
        _clean(movement)
        movement.save()
        write_audit(
            entity_type='consumable',
            entity_id=lot.pk,
            action='update',
            user=user,
            before=before,
            after=_consumable_lot_snapshot(lot),
            reason=f'Stock adjustment ({direction}): {reason.strip()}',
            request=request,
        )
    return movement
