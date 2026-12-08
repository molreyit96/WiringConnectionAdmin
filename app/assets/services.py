from datetime import date, datetime
from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Max
from django.utils import timezone

from workOrder.models import Employee, Locations

from assets import permissions, selectors
from assets.models import (
    Asset,
    AssetAssignment,
    AssetAuditLog,
    AssetCategory,
    AssetPhoto,
    AssetVersion,
    ComputerAssetDetail,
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
    return {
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
    }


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
        snapshot=_asset_snapshot(asset),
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

    try:
        with transaction.atomic():
            asset = Asset.objects.select_for_update().select_related(
                'category',
                'current_warehouse',
            ).get(pk=asset.pk)
            if not asset.is_active or asset.status != 'available':
                raise AssetValidationError('Only available assets can be assigned.')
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
            assignment = AssetAssignment.objects.select_for_update().select_related(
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

    try:
        with transaction.atomic():
            asset = Asset.objects.select_for_update().select_related('category').get(pk=asset.pk)
            current = asset.assignments.select_for_update().select_related(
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
    if not employee.is_active or employee.is_read_only or not (
        employee.is_admin or employee.is_superAdmin
    ):
        raise AssetValidationError(
            'Asset cost permission can only be assigned to active administrators.'
        )
    before = {'is_asset_cost_manager': employee.is_asset_cost_manager}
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
