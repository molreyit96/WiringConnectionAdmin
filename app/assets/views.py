import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import urlencode
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from assets import (
    capture_script,
    forms,
    permissions,
    register_scan_script,
    reports,
    selectors,
    self_scan_script,
    services,
)
from assets.models import (
    Asset,
    AssetAssignment,
    AssetCategory,
    AssetTransfer,
    AssetVersion,
    CaptureDevice,
    CaptureTicket,
    ConsumableLot,
    ConsumableMaterial,
    ConsumableMovement,
    InventoryCodeSettings,
    Provider,
    Warehouse,
)
from workOrder.models import workOrder


def _base_context(request):
    return {'emp': permissions.get_employee(request.user)}


def _paginate(request, items, per_page=10, param='page'):
    return Paginator(items, per_page).get_page(request.GET.get(param))


def _pager(request, page_obj, param='page'):
    params = request.GET.copy()
    params.pop(param, None)
    return {
        'page_obj': page_obj,
        'param': param,
        'querystring': params.urlencode(),
        'page_range': list(
            page_obj.paginator.get_elided_page_range(page_obj.number, on_each_side=2, on_ends=1)
        ),
    }


def _pagination_context(request, page_obj):
    pager = _pager(request, page_obj)
    return {'page_obj': page_obj, 'querystring': pager['querystring'], 'pager': pager}


def _require_manage(request):
    if not permissions.can_manage_assets(request.user):
        raise PermissionDenied('You do not have permission to manage asset inventory.')


def _require_assign(request):
    if not permissions.can_assign_assets(request.user):
        raise PermissionDenied('You do not have permission to assign assets.')


@login_required(login_url='/home/')
def dashboard(request):
    if not permissions.can_view_assets(request.user):
        raise PermissionDenied('You do not have permission to view asset inventory.')
    context = _base_context(request)
    context.update(selectors.dashboard_counts(request.user))
    context['recent_assignments'] = selectors.assignment_list_for_user(
        request.user,
        scope='active',
    )[:10]
    context['pending_returns'] = selectors.dashboard_pending_returns(request.user)
    context['data_scope'] = selectors.dashboard_scope_label(request.user)
    context['can_manage'] = permissions.can_manage_assets(request.user)
    context['can_assign'] = permissions.can_assign_assets(request.user)
    context['can_report'] = permissions.can_view_reports(request.user)
    context['pending_review_count'] = (
        selectors.pending_review_count(request.user) if context['can_manage'] else 0
    )
    context['scan_alert_count'] = (
        selectors.scan_alert_count(request.user) if context['can_manage'] else 0
    )
    context['pending_location_count'] = (
        selectors.pending_location_count(request.user) if context['can_manage'] else 0
    )
    return render(request, 'assets/dashboard.html', context)


@login_required(login_url='/home/')
def category_list(request):
    _require_manage(request)
    context = _base_context(request)
    categories = _paginate(request, selectors.category_list(include_inactive=True))
    context.update(_pagination_context(request, categories))
    context['categories'] = categories
    return render(request, 'assets/category_list.html', context)


@login_required(login_url='/home/')
def category_create(request):
    _require_manage(request)
    form = forms.AssetCategoryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            services.create_category(request.user, form.cleaned_data, request=request)
            messages.success(request, 'Asset category created.')
            return redirect('assets:category_list')
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'title': 'New Asset Category'})
    return render(request, 'assets/category_form.html', context)


@login_required(login_url='/home/')
def category_update(request, category_id):
    _require_manage(request)
    category = get_object_or_404(AssetCategory, pk=category_id)
    form = forms.AssetCategoryForm(request.POST or None, instance=category)
    if request.method == 'POST' and form.is_valid():
        try:
            stored_category = AssetCategory.objects.get(pk=category.pk)
            services.update_category(request.user, stored_category, form.cleaned_data, request=request)
            messages.success(request, 'Asset category updated.')
            return redirect('assets:category_list')
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'category': category, 'title': 'Edit Asset Category'})
    return render(request, 'assets/category_form.html', context)


@login_required(login_url='/home/')
@require_POST
def category_toggle(request, category_id):
    _require_manage(request)
    category = get_object_or_404(AssetCategory, pk=category_id)
    try:
        services.toggle_category(request.user, category, request=request)
        messages.success(request, 'Asset category status updated.')
    except services.AssetServiceError as exc:
        messages.error(request, str(exc))
    return redirect('assets:category_list')


@login_required(login_url='/home/')
def warehouse_list(request):
    _require_manage(request)
    context = _base_context(request)
    warehouses = _paginate(request, selectors.warehouse_list(include_inactive=True))
    context.update(_pagination_context(request, warehouses))
    context['warehouses'] = warehouses
    return render(request, 'assets/warehouse_list.html', context)


@login_required(login_url='/home/')
def warehouse_create(request):
    _require_manage(request)
    form = forms.WarehouseForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            services.create_warehouse(request.user, form.cleaned_data, request=request)
            messages.success(request, 'Warehouse created.')
            return redirect('assets:warehouse_list')
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'title': 'New Warehouse'})
    return render(request, 'assets/warehouse_form.html', context)


@login_required(login_url='/home/')
def warehouse_update(request, warehouse_id):
    _require_manage(request)
    warehouse = get_object_or_404(Warehouse, pk=warehouse_id)
    form = forms.WarehouseForm(request.POST or None, instance=warehouse)
    if request.method == 'POST' and form.is_valid():
        try:
            stored_warehouse = Warehouse.objects.get(pk=warehouse.pk)
            services.update_warehouse(request.user, stored_warehouse, form.cleaned_data, request=request)
            messages.success(request, 'Warehouse updated.')
            return redirect('assets:warehouse_list')
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'warehouse': warehouse, 'title': 'Edit Warehouse'})
    return render(request, 'assets/warehouse_form.html', context)


@login_required(login_url='/home/')
@require_POST
def warehouse_toggle(request, warehouse_id):
    _require_manage(request)
    warehouse = get_object_or_404(Warehouse, pk=warehouse_id)
    try:
        services.toggle_warehouse(request.user, warehouse, request=request)
        messages.success(request, 'Warehouse status updated.')
    except services.AssetServiceError as exc:
        messages.error(request, str(exc))
    return redirect('assets:warehouse_list')


@login_required(login_url='/home/')
def asset_list(request):
    if not permissions.can_view_assets(request.user):
        raise PermissionDenied('You do not have permission to view asset inventory.')
    category_id = request.GET.get('category') or None
    status = request.GET.get('status') or None
    warehouse_id = request.GET.get('warehouse') or None
    search = request.GET.get('search') or None
    can_manage = permissions.can_manage_assets(request.user)
    review = request.GET.get('review') or ''
    if review not in ('pending', 'scan_alerts', 'pending_location') or (
        review in ('scan_alerts', 'pending_location') and not can_manage
    ):
        review = ''
    assets = _paginate(
        request,
        selectors.asset_list_for_user(
            request.user,
            category=category_id,
            status=status,
            warehouse=warehouse_id,
            search=search,
            needs_review=True if review == 'pending' else None,
            scan_alerts=review == 'scan_alerts',
            pending_location=review == 'pending_location',
        ),
    )
    context = _base_context(request)
    context.update(_pagination_context(request, assets))
    context.update(
        {
            'assets': assets,
            'categories': selectors.category_list(),
            'warehouses': selectors.warehouse_list(),
            'status_choices': list(Asset._meta.get_field('status').choices)
            + [(selectors.DISCONTINUED_OR_RETIRED, 'Discontinued / retired')],
            'selected_category': category_id,
            'selected_status': status,
            'selected_warehouse': warehouse_id,
            'search': search or '',
            'selected_review': review,
            'can_manage': can_manage,
            'can_view_cost': permissions.can_view_cost(request.user),
        }
    )
    return render(request, 'assets/asset_list.html', context)


@login_required(login_url='/home/')
def asset_create(request):
    _require_manage(request)
    can_manage_cost = permissions.can_view_cost(request.user)
    form = forms.AssetForm(request.POST or None, request.FILES or None, can_manage_cost=can_manage_cost)
    if request.method == 'POST' and form.is_valid():
        try:
            asset = services.create_asset(request.user, form.cleaned_data, request=request)
            messages.success(request, 'Asset created.')
            return redirect('assets:asset_detail', asset_id=asset.pk)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update(
        {
            'form': form,
            'title': 'New Asset',
            'can_view_cost': can_manage_cost,
        }
    )
    return render(request, 'assets/asset_form.html', context)


@login_required(login_url='/home/')
def asset_update(request, asset_id):
    _require_manage(request)
    asset = get_object_or_404(
        Asset.objects.select_related('category', 'current_warehouse'),
        pk=asset_id,
    )
    can_manage_cost = permissions.can_view_cost(request.user)
    form = forms.AssetForm(
        request.POST or None,
        request.FILES or None,
        instance=asset,
        can_manage_cost=can_manage_cost,
    )
    if request.method == 'POST' and form.is_valid():
        try:
            stored_asset = Asset.objects.select_related('category', 'current_warehouse').get(pk=asset.pk)
            services.update_asset(request.user, stored_asset, form.cleaned_data, request=request)
            messages.success(request, 'Asset updated.')
            return redirect('assets:asset_detail', asset_id=asset.pk)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update(
        {
            'form': form,
            'asset': asset,
            'title': 'Edit Asset',
            'can_view_cost': can_manage_cost,
        }
    )
    return render(request, 'assets/asset_form.html', context)


@login_required(login_url='/home/')
def asset_detail(request, asset_id):
    asset = selectors.asset_detail_for_user(request.user, asset_id)
    if not asset:
        if Asset.objects.filter(pk=asset_id).exists():
            raise PermissionDenied('You do not have permission to view this asset.')
        raise Http404('Asset not found.')
    can_manage = permissions.can_manage_assets(request.user)
    is_computer = asset.category.kind in ('computer', 'tablet')
    is_uniform = asset.category.kind == 'uniform'
    is_vehicle = asset.category.kind == 'vehicle'
    computer_detail = selectors.computer_detail_for_asset(asset) if is_computer else None
    uniform_detail = asset.uniform_detail if is_uniform and hasattr(asset, 'uniform_detail') else None
    vehicle_detail = asset.vehicle_detail if is_vehicle and hasattr(asset, 'vehicle_detail') else None
    technical_form = None
    if is_computer:
        if request.method == 'POST':
            _require_manage(request)
            technical_form = forms.ComputerAssetDetailForm(
                request.POST,
                instance=computer_detail,
            )
            if technical_form.is_valid():
                try:
                    services.update_computer_detail(
                        request.user,
                        asset,
                        technical_form.cleaned_data,
                        request=request,
                    )
                    messages.success(request, 'Technical sheet updated.')
                    return redirect('assets:asset_detail', asset_id=asset.pk)
                except services.AssetServiceError as exc:
                    technical_form.add_error(None, str(exc))
        else:
            technical_form = forms.ComputerAssetDetailForm(instance=computer_detail)
    show_history = is_computer or is_uniform or is_vehicle
    versions = selectors.asset_versions(asset) if show_history else AssetVersion.objects.none()
    active_assignment = selectors.active_assignment_for_asset(asset)
    can_self_scan = bool(
        is_computer
        and not can_manage
        and active_assignment
        and getattr(settings, 'ASSETS_SELF_SCAN_ENABLED', True)
        and permissions.can_self_scan(permissions.get_employee(request.user), active_assignment)
    )
    assignments = _paginate(request, selectors.assignments_for_asset(asset), param='assignments_page')
    movements = _paginate(request, selectors.asset_movements(asset), param='movements_page')
    versions_page = _paginate(request, versions, param='versions_page')
    technical_active = bool(technical_form and technical_form.is_bound) or (
        is_computer and request.GET.get('tab') == 'technical'
    )
    history_active = show_history and 'versions_page' in request.GET
    can_view_software = is_computer and permissions.can_view_software(request.user, asset)
    for version in versions_page:
        version.visible_changes = selectors.visible_changed_fields(version.changed_fields, can_view_software)
    software_search = request.GET.get('software_q', '').strip()
    software_page = None
    software_total = 0
    ultima_captura = None
    if can_view_software:
        software_todo = selectors.software_for_asset(request.user, asset)
        software_total = software_todo.count()
        ultima_captura = software_todo.order_by('-captured_at').first()
        software_page = _paginate(
            request,
            selectors.software_for_asset(request.user, asset, search=software_search),
            param='software_page',
        )
    can_assign_code = bool(
        not asset.inventory_number and permissions.can_assign_inventory_code(request.user, asset)
    )
    codigo_config = InventoryCodeSettings.load() if can_assign_code else None
    pending_location_form = None
    if can_manage and active_assignment and active_assignment.location_id is None:
        pending_location_form = forms.PendingLocationForm()
    software_active = bool(
        can_view_software
        and not technical_active
        and not history_active
        and (
            'software_page' in request.GET
            or 'software_q' in request.GET
            or request.GET.get('tab') == 'software'
        )
    )
    context = _base_context(request)
    context.update(
        {
            'asset': asset,
            'active_assignment': active_assignment,
            'can_self_scan': can_self_scan,
            'assignments': assignments,
            'assignments_pager': _pager(request, assignments, 'assignments_page'),
            'movements': movements,
            'movements_pager': _pager(request, movements, 'movements_page'),
            'audit_logs': selectors.asset_audit_logs(asset),
            'can_manage': can_manage,
            'can_assign': permissions.can_assign_assets(request.user),
            'can_view_cost': permissions.can_view_cost(request.user),
            'is_computer': is_computer,
            'is_uniform': is_uniform,
            'is_vehicle': is_vehicle,
            'show_history': show_history,
            'computer_detail': computer_detail,
            'uniform_detail': uniform_detail,
            'vehicle_detail': vehicle_detail,
            'vehicle_alerts': selectors.vehicle_document_alerts(vehicle_detail),
            'technical_form': technical_form,
            'technical_active': technical_active,
            'versions': versions_page,
            'versions_pager': _pager(request, versions_page, 'versions_page'),
            'history_active': history_active,
            'can_view_software': can_view_software,
            'software': software_page if software_page is not None else [],
            'software_pager': _pager(request, software_page, 'software_page') if software_page is not None else None,
            'software_search': software_search,
            'software_total': software_total,
            'software_last_capture': ultima_captura,
            'software_active': software_active,
            'current_version': versions.first(),
            'capture_devices': selectors.capture_devices_for_user(request.user) if can_manage else [],
            'open_dispute': selectors.open_dispute_for_asset(asset) if can_manage else None,
            'can_assign_code': can_assign_code,
            'code_generation_enabled': bool(codigo_config and codigo_config.enabled),
            'pending_location_form': pending_location_form,
        }
    )
    return render(request, 'assets/asset_detail.html', context)


@login_required(login_url='/home/')
@require_POST
def asset_scan_alert_review(request, asset_id):
    _require_manage(request)
    asset = get_object_or_404(Asset, pk=asset_id)
    try:
        services.clear_scan_alert(request.user, asset, request=request)
    except services.AssetValidationError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, 'Scan alert marked as reviewed.')
    return redirect('assets:asset_detail', asset_id=asset.pk)


@login_required(login_url='/home/')
@require_POST
def asset_inventory_code(request, asset_id):
    asset = selectors.asset_detail_for_user(request.user, asset_id)
    if not asset:
        if Asset.objects.filter(pk=asset_id).exists():
            raise PermissionDenied('You do not have permission to view this asset.')
        raise Http404('Asset not found.')
    try:
        actualizado = services.assign_inventory_code(
            request.user,
            asset,
            request.POST.get('inventory_number', ''),
            request=request,
        )
    except services.AssetPermissionDenied as exc:
        raise PermissionDenied(str(exc))
    except services.AssetValidationError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f'Inventory number {actualizado.inventory_number} assigned.')
    return redirect('assets:asset_detail', asset_id=asset.pk)


@login_required(login_url='/home/')
@require_POST
def assignment_location(request, assignment_id):
    _require_manage(request)
    assignment = get_object_or_404(AssetAssignment, pk=assignment_id)
    form = forms.PendingLocationForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Choose an active location.')
    else:
        try:
            services.set_assignment_location(
                request.user,
                assignment,
                form.cleaned_data['location'],
                request=request,
            )
        except services.AssetValidationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, f'Location set to {form.cleaned_data["location"].name}.')
    return redirect('assets:asset_detail', asset_id=assignment.asset_id)


@login_required(login_url='/home/')
def inventory_code_settings(request):
    if not permissions.can_configure_inventory_code(request.user):
        raise PermissionDenied('Only a super admin can configure inventory codes.')
    configuracion = InventoryCodeSettings.load()
    form = forms.InventoryCodeSettingsForm(request.POST or None, instance=configuracion)
    if request.method == 'POST' and form.is_valid():
        try:
            services.update_inventory_code_settings(request.user, form.cleaned_data, request=request)
        except services.AssetValidationError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, 'Inventory code settings saved.')
            return redirect('assets:inventory_code_settings')
    configuracion = InventoryCodeSettings.load()
    context = _base_context(request)
    context.update(
        {
            'form': form,
            'settings_record': configuracion,
            'next_code': configuracion.format_code(configuracion.next_number),
            'pending_review_count': selectors.pending_review_count(request.user),
        }
    )
    return render(request, 'assets/inventory_code_settings.html', context)


@login_required(login_url='/home/')
def transfer_resolve(request, transfer_id):
    _require_manage(request)
    transfer = selectors.transfer_for_resolution(transfer_id)
    if not transfer:
        raise Http404('Transfer not found.')
    note = ''
    if request.method == 'POST':
        note = request.POST.get('note', '')
        decision = request.POST.get('decision')
        try:
            resuelto = services.resolve_transfer(request.user, transfer, decision, note, request=request)
        except services.AssetValidationError as exc:
            messages.error(request, str(exc))
        else:
            if resuelto.status == 'reverted':
                messages.success(request, f'Transfer reverted. The computer is assigned again to {transfer.from_name}.')
            elif resuelto.status == 'closed':
                messages.success(request, 'Dispute closed. The computer changed hands after the transfer.')
            else:
                messages.success(request, f'Transfer confirmed. The computer stays with {transfer.to_name}.')
            return redirect('assets:asset_detail', asset_id=transfer.asset_id)
        transfer = selectors.transfer_for_resolution(transfer_id)
    context = _base_context(request)
    context.update({'transfer': transfer, 'note': note})
    return render(request, 'assets/transfer_resolve.html', context)


@login_required(login_url='/home/')
def asset_technical_pdf(request, asset_id):
    asset = selectors.asset_detail_for_user(request.user, asset_id)
    if not asset:
        if Asset.objects.filter(pk=asset_id).exists():
            raise PermissionDenied('You do not have permission to view this asset.')
        raise Http404('Asset not found.')
    if asset.category.kind not in ('computer', 'tablet'):
        raise Http404('Technical sheets are only available for computers and tablets.')
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="{reports.report_filename(f"asset-{asset.pk}-technical", extension="pdf")}"'
    )
    return reports.write_asset_technical_pdf(response, request.user, asset)


@login_required(login_url='/home/')
def asset_photo_add(request, asset_id):
    _require_manage(request)
    asset = get_object_or_404(Asset, pk=asset_id)
    form = forms.AssetPhotoForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        try:
            services.add_asset_photo(
                request.user,
                asset,
                form.cleaned_data['image'],
                caption=form.cleaned_data.get('caption'),
                is_primary=form.cleaned_data.get('is_primary', False),
                request=request,
            )
            messages.success(request, 'Asset photo added.')
            return redirect('assets:asset_detail', asset_id=asset.pk)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'asset': asset, 'title': 'Add Asset Photo'})
    return render(request, 'assets/asset_photo_form.html', context)


@login_required(login_url='/home/')
def asset_move(request, asset_id):
    _require_manage(request)
    asset = get_object_or_404(Asset.objects.select_related('current_warehouse'), pk=asset_id)
    form = forms.WarehouseMovementForm(request.POST or None, asset=asset)
    if request.method == 'POST' and form.is_valid():
        try:
            services.move_asset(
                request.user,
                asset,
                form.cleaned_data['to_warehouse'],
                form.cleaned_data['reason'],
                movement_type=form.cleaned_data['movement_type'],
                notes=form.cleaned_data.get('notes'),
                request=request,
            )
            messages.success(request, 'Warehouse movement recorded.')
            return redirect('assets:asset_detail', asset_id=asset.pk)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'asset': asset, 'title': 'Move Asset'})
    return render(request, 'assets/asset_move_form.html', context)


@login_required(login_url='/home/')
def asset_discontinue(request, asset_id):
    _require_manage(request)
    asset = get_object_or_404(Asset.objects.select_related('current_warehouse'), pk=asset_id)
    form = forms.DiscontinueForm(request.POST or None, asset=asset)
    if request.method == 'POST' and form.is_valid():
        try:
            services.discontinue_asset(
                request.user,
                asset,
                form.cleaned_data['to_warehouse'],
                form.cleaned_data['reason'],
                final_status=form.cleaned_data['final_status'],
                notes=form.cleaned_data.get('notes'),
                request=request,
            )
            messages.success(request, 'Asset status updated.')
            return redirect('assets:asset_detail', asset_id=asset.pk)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'asset': asset, 'title': 'Discontinue Asset'})
    return render(request, 'assets/asset_move_form.html', context)


@login_required(login_url='/home/')
def assign_asset(request, asset_id):
    _require_assign(request)
    asset = get_object_or_404(Asset.objects.select_related('category', 'current_warehouse'), pk=asset_id)
    if not selectors.can_view_asset(request.user, asset):
        raise PermissionDenied('You do not have permission to assign this asset.')
    employee = permissions.get_employee(request.user)
    manager_location = None
    if permissions.is_manager(request.user):
        manager_location = employee.Location if employee else None
    form = forms.AssignmentForm(
        request.POST or None,
        manager_location=manager_location,
    )
    if request.method == 'POST' and form.is_valid():
        try:
            services.assign_asset(
                request.user,
                asset,
                form.cleaned_data['employee'],
                location=form.cleaned_data['location'],
                assigned_at=form.cleaned_data['assigned_at'],
                observations=form.cleaned_data.get('observations'),
                request=request,
            )
            messages.success(request, 'Asset assigned.')
            return redirect('assets:asset_detail', asset_id=asset.pk)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'asset': asset, 'title': 'Assign Asset'})
    return render(request, 'assets/assignment_form.html', context)


@login_required(login_url='/home/')
def assignment_list(request):
    if not permissions.can_view_assets(request.user):
        raise PermissionDenied('You do not have permission to view assignments.')
    scope = request.GET.get('scope', 'active')
    if scope not in ('active', 'history', 'pending'):
        scope = 'active'
    assignments = _paginate(
        request,
        selectors.assignment_list_for_user(request.user, scope=scope).select_related(
            'asset',
            'asset__category',
            'employee',
            'location',
        ),
    )
    if scope == 'pending':
        for assignment in assignments:
            assignment.termination_date_display = selectors.format_termination_date(
                assignment.employee.termination_date
            )
    context = _base_context(request)
    context.update(_pagination_context(request, assignments))
    context.update(
        {
            'assignments': assignments,
            'scope': scope,
            'can_assign': permissions.can_assign_assets(request.user),
        }
    )
    return render(request, 'assets/assignment_list.html', context)


@login_required(login_url='/home/')
def assignment_return(request, assignment_id):
    _require_assign(request)
    assignment = get_object_or_404(
        AssetAssignment.objects.select_related('asset', 'employee', 'location'),
        pk=assignment_id,
    )
    if not permissions.can_access_location(request.user, assignment.location):
        raise PermissionDenied('You do not have permission to return this asset.')
    form = forms.ReturnForm(
        request.POST or None,
        asset=assignment.asset,
        can_discontinue=permissions.can_manage_assets(request.user),
    )
    if request.method == 'POST' and form.is_valid():
        try:
            services.return_assignment(
                request.user,
                assignment,
                form.cleaned_data['reason'],
                returned_at=form.cleaned_data['returned_at'],
                final_status=form.cleaned_data['final_status'],
                destination_warehouse=form.cleaned_data.get('destination_warehouse'),
                request=request,
            )
            messages.success(request, 'Asset returned.')
            return redirect('assets:assignment_list')
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'assignment': assignment, 'title': 'Return Asset'})
    return render(request, 'assets/return_form.html', context)


@login_required(login_url='/home/')
def assignment_reassign(request, assignment_id):
    _require_assign(request)
    assignment = get_object_or_404(
        AssetAssignment.objects.select_related('asset', 'employee', 'location'),
        pk=assignment_id,
    )
    if not permissions.can_access_location(request.user, assignment.location):
        raise PermissionDenied('You do not have permission to reassign this asset.')
    employee = permissions.get_employee(request.user)
    manager_location = employee.Location if permissions.is_manager(request.user) and employee else None
    form = forms.ReassignForm(request.POST or None, manager_location=manager_location)
    if request.method == 'POST' and form.is_valid():
        try:
            services.reassign_asset(
                request.user,
                assignment.asset,
                form.cleaned_data['employee'],
                form.cleaned_data['location'],
                form.cleaned_data['reason'],
                assigned_at=form.cleaned_data['assigned_at'],
                observations=form.cleaned_data.get('observations'),
                request=request,
            )
            messages.success(request, 'Asset reassigned.')
            return redirect('assets:assignment_list')
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'assignment': assignment, 'title': 'Reassign Asset'})
    return render(request, 'assets/assignment_form.html', context)


@login_required(login_url='/home/')
def my_assets(request):
    employee = permissions.get_employee(request.user)
    assignments = list(selectors.my_assignments(employee))
    self_scan_enabled = getattr(settings, 'ASSETS_SELF_SCAN_ENABLED', True)
    scannable = {
        assignment.pk
        for assignment in assignments
        if self_scan_enabled and permissions.can_self_scan(employee, assignment)
    }
    tickets = selectors.latest_scan_tickets(
        request.user,
        [assignment.asset_id for assignment in assignments if assignment.pk in scannable],
    )
    rows = []
    for assignment in assignments:
        ticket = tickets.get(assignment.asset_id) if assignment.pk in scannable else None
        rows.append(
            {
                'assignment': assignment,
                'can_scan': assignment.pk in scannable,
                'scan': selectors.scan_ticket_status(ticket) if ticket else None,
            }
        )
    rows = _paginate(request, rows)
    can_register_scan = self_scan_enabled and bool(employee) and request.user.is_active
    register_ticket = selectors.open_register_ticket(request.user) if can_register_scan else None
    context = _base_context(request)
    context.update(_pagination_context(request, rows))
    context.update(
        {
            'rows': rows,
            'self_scan_enabled': self_scan_enabled,
            'has_scannable': bool(scannable),
            'can_register_scan': can_register_scan,
            'register_scan': selectors.scan_ticket_status(register_ticket) if register_ticket else None,
            'transfers_out': selectors.transfers_from_employee(employee),
            'can_view_cost': False,
        }
    )
    return render(request, 'assets/my_assets.html', context)


def _self_scan_error(code, message, status):
    return JsonResponse(
        {
            'error': message,
            'error_code': code,
            'errors': [message],
            'updated_fields': [],
            'missing_fields': [],
        },
        status=status,
    )


def _scan_ticket_error(request, exc):
    if 'application/json' in request.headers.get('Accept', ''):
        return _self_scan_error(exc.code, str(exc), exc.status)
    if exc.status == 404:
        raise Http404(str(exc))
    messages.error(request, str(exc))
    return redirect('assets:my_assets')


def _scan_script_response(script, filename, ticket):
    response = HttpResponse(script, content_type='application/octet-stream')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response['X-Scan-Ticket-Id'] = str(ticket.pk)
    response['X-Scan-Status-Url'] = reverse('assets:my_asset_scan_status', args=[ticket.pk])
    response['X-Scan-Cancel-Url'] = reverse('assets:my_asset_scan_cancel', args=[ticket.pk])
    if ticket.purpose == 'register':
        response['X-Scan-Confirm-Url'] = reverse('assets:my_asset_scan_confirm', args=[ticket.pk])
    response['Cache-Control'] = 'no-store'
    return response


@login_required(login_url='/home/')
@require_POST
def my_asset_scan(request, assignment_id):
    assignment = get_object_or_404(
        AssetAssignment.objects.select_related('asset__category'),
        pk=assignment_id,
    )
    try:
        ticket, token = services.issue_scan_ticket(request.user, assignment, request=request)
    except services.SelfScanError as exc:
        return _scan_ticket_error(request, exc)
    script = self_scan_script.build_scan_script(
        request.build_absolute_uri(reverse('assets:api_self_scan')),
        token,
        assignment.asset_id,
    )
    return _scan_script_response(script, f'scan-{assignment.asset_id}.cmd', ticket)


@login_required(login_url='/home/')
@require_POST
def my_asset_register_scan(request):
    confirmado = request.POST.get('ownership_confirmed', '').lower() in ('1', 'on', 'true')
    try:
        ticket, token = services.issue_register_ticket(request.user, confirmado, request=request)
    except services.SelfScanError as exc:
        return _scan_ticket_error(request, exc)
    script = register_scan_script.build_register_script(
        request.build_absolute_uri(reverse('assets:api_register_scan')),
        token,
    )
    return _scan_script_response(script, 'register-scan.cmd', ticket)


@login_required(login_url='/home/')
def my_asset_scan_status(request, ticket_id):
    ticket = get_object_or_404(CaptureTicket, pk=ticket_id, user=request.user)
    response = JsonResponse(selectors.scan_ticket_status(ticket))
    response['Cache-Control'] = 'no-store'
    return response



@login_required(login_url='/home/')
@require_POST
def my_asset_scan_cancel(request, ticket_id):
    ticket = get_object_or_404(CaptureTicket, pk=ticket_id, user=request.user)
    wants_json = 'application/json' in request.headers.get('Accept', '')
    try:
        ticket = services.cancel_scan_ticket(request.user, ticket, request=request)
    except services.SelfScanError as exc:
        if wants_json:
            return _self_scan_error(exc.code, str(exc), exc.status)
        messages.error(request, str(exc))
        return redirect('assets:my_assets')
    if wants_json:
        return JsonResponse(selectors.scan_ticket_status(ticket))
    messages.success(request, 'Scan cancelled.')
    return redirect('assets:my_assets')


@login_required(login_url='/home/')
@require_POST
def my_asset_scan_confirm(request, ticket_id):
    ticket = get_object_or_404(CaptureTicket, pk=ticket_id, user=request.user, purpose='register')
    try:
        services.confirm_scan_transfer(request.user, ticket, request=request)
    except services.SelfScanError as exc:
        return _scan_ticket_error(request, exc)
    ticket.refresh_from_db()
    estado = selectors.scan_ticket_status(ticket)
    if 'application/json' in request.headers.get('Accept', ''):
        return JsonResponse(estado)
    messages.success(request, estado['message'])
    return redirect('assets:my_assets')


@login_required(login_url='/home/')
@require_POST
def my_asset_transfer_dispute(request, transfer_id):
    transfer = get_object_or_404(
        AssetTransfer.objects.select_related('from_assignment'),
        pk=transfer_id,
    )
    try:
        services.dispute_transfer(request.user, transfer, request.POST.get('reason'), request=request)
    except services.AssetPermissionDenied:
        raise Http404('Transfer not found.')
    except services.AssetValidationError as exc:
        messages.error(request, str(exc))
        return redirect('assets:my_assets')
    messages.success(request, 'Transfer disputed. An administrator will review it.')
    return redirect('assets:my_assets')


@csrf_exempt
@require_POST
def api_self_scan(request):
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except (UnicodeDecodeError, json.JSONDecodeError):
        payload = None
    try:
        asset, result = services.self_scan_capture(_bearer_token(request), payload, request=request)
    except services.SelfScanError as exc:
        return _self_scan_error(exc.code, str(exc), exc.status)
    return JsonResponse(
        {
            'asset_id': asset.pk,
            'updated_fields': result['updated_fields'],
            'missing_fields': result['missing_fields'],
            'errors': [],
            'error_code': None,
        }
    )


@csrf_exempt
@require_POST
def api_register_scan(request):
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except (UnicodeDecodeError, json.JSONDecodeError):
        payload = None
    try:
        outcome, asset, info = services.register_scan_capture(_bearer_token(request), payload, request=request)
    except services.SelfScanError as exc:
        return _self_scan_error(exc.code, str(exc), exc.status)
    return JsonResponse(
        {
            'status': outcome,
            'asset_id': asset.pk,
            'current_holder': info['current_holder'],
            'alert': info['alert'],
            'updated_fields': info['updated_fields'],
            'missing_fields': info['missing_fields'],
            'errors': [],
            'error_code': None,
        }
    )


@login_required(login_url='/home/')
def cost_manager_list(request):
    _require_manage(request)
    search = request.GET.get('search', '').strip()
    employees = _paginate(request, selectors.cost_manager_employees(search))
    context = _base_context(request)
    context.update(_pagination_context(request, employees))
    context['employees'] = employees
    context['search'] = search
    context['can_grant_cost'] = permissions.can_grant_cost(request.user)
    return render(request, 'assets/cost_manager_list.html', context)


@login_required(login_url='/home/')
@require_POST
def cost_manager_toggle(request, employee_id):
    _require_manage(request)
    from workOrder.models import Employee

    employee = get_object_or_404(Employee, pk=employee_id)
    try:
        services.set_cost_manager(
            request.user,
            employee,
            not employee.is_asset_cost_manager,
            request=request,
        )
        messages.success(request, 'Asset cost permission updated.')
    except services.AssetServiceError as exc:
        messages.error(request, str(exc))
    params = {}
    search = request.POST.get('return_search', '').strip()
    page = request.POST.get('return_page', '').strip()
    if search:
        params['search'] = search
    if page.isdigit():
        params['page'] = page
    url = reverse('assets:cost_manager_list')
    return redirect(f'{url}?{urlencode(params)}' if params else url)


@login_required(login_url='/home/')
def report_list(request):
    if not permissions.can_view_reports(request.user):
        raise PermissionDenied('You do not have permission to view asset reports.')
    filters = reports.clean_filters(request.GET)
    queryset = reports.asset_report_queryset(request.user, filters)
    page = _paginate(request, queryset)
    context = _base_context(request)
    context.update(reports.report_filter_options(request.user))
    context.update(_pagination_context(request, page))
    context.update(
        {
            'rows': reports.asset_report_rows(request.user, page.object_list),
            'filters': filters,
            'can_view_cost': permissions.can_view_cost(request.user),
            'report_count': page.paginator.count,
        }
    )
    return render(request, 'assets/report_list.html', context)


@login_required(login_url='/home/')
def report_export(request):
    if not permissions.can_view_reports(request.user):
        raise PermissionDenied('You do not have permission to export asset reports.')
    filters = reports.clean_filters(request.GET)
    queryset = reports.asset_report_queryset(request.user, filters)
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{reports.report_filename()}"'
    return reports.write_asset_report_csv(response, request.user, queryset)


@login_required(login_url='/home/')
def report_export_excel(request):
    if not permissions.can_view_reports(request.user):
        raise PermissionDenied('You do not have permission to export asset reports.')
    filters = reports.clean_filters(request.GET)
    queryset = reports.asset_report_queryset(request.user, filters)
    response = HttpResponse(content_type='application/vnd.ms-excel')
    response['Content-Disposition'] = (
        f'attachment; filename="{reports.report_filename(extension="xls")}"'
    )
    return reports.write_asset_report_excel(response, request.user, queryset)


@login_required(login_url='/home/')
def report_export_pdf(request):
    if not permissions.can_view_reports(request.user):
        raise PermissionDenied('You do not have permission to export asset reports.')
    filters = reports.clean_filters(request.GET)
    queryset = reports.asset_report_queryset(request.user, filters)
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="{reports.report_filename(extension="pdf")}"'
    )
    return reports.write_asset_report_pdf(response, request.user, queryset)


def _bearer_token(request):
    header = request.META.get('HTTP_AUTHORIZATION', '').strip()
    scheme, separator, token = header.partition(' ')
    if not separator or scheme.lower() != 'bearer':
        return None
    return token.strip() or None


@csrf_exempt
@require_POST
def api_capture(request):
    token = _bearer_token(request)
    device = services.authenticate_capture_device(token, request=request)
    if not device:
        return JsonResponse(
            {
                'error': 'A valid capture device token is required.',
                'updated_fields': [],
                'missing_fields': [],
                'errors': ['A valid capture device token is required.'],
            },
            status=401,
        )
    if request.content_type != 'application/json':
        message = 'Content-Type must be application/json.'
        return JsonResponse(
            {
                'error': message,
                'updated_fields': [],
                'missing_fields': [],
                'errors': [message],
            },
            status=400,
        )
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except (UnicodeDecodeError, json.JSONDecodeError):
        message = 'The request body is not valid JSON.'
        return JsonResponse(
            {
                'error': message,
                'updated_fields': [],
                'missing_fields': [],
                'errors': [message],
            },
            status=400,
        )
    if not isinstance(payload, dict):
        message = 'The capture payload must be a JSON object.'
        return JsonResponse(
            {
                'error': message,
                'updated_fields': [],
                'missing_fields': [],
                'errors': [message],
            },
            status=400,
        )
    try:
        asset, created, result = services.capture_asset(device, payload, request=request)
    except services.AssetServiceError as exc:
        return JsonResponse(
            {
                'error': str(exc),
                'updated_fields': [],
                'missing_fields': [],
                'errors': [str(exc)],
            },
            status=400,
        )
    response = JsonResponse(
        {
            'asset_id': asset.pk,
            'created': created,
            'inventory_number': asset.inventory_number,
            'status': asset.status,
            'updated_fields': result['updated_fields'],
            'missing_fields': result['missing_fields'],
            'errors': [],
        },
        status=201 if created else 200,
    )
    response['Cache-Control'] = 'no-store'
    return response


@login_required(login_url='/home/')
def capture_device_list(request):
    _require_manage(request)
    form = forms.CaptureDeviceForm(request.POST or None)
    issued_device = None
    issued_token = None
    if request.method == 'POST' and form.is_valid():
        employee = form.cleaned_data['employee']
        try:
            issued_device, issued_token = services.issue_capture_device(
                employee.user,
                form.cleaned_data['device_name'],
                form.cleaned_data['device_identifier'],
                created_by=request.user,
                request=request,
                expires_in_days=forms.expiry_days(form.cleaned_data['expires_in']),
            )
            messages.success(request, 'Capture device token issued. Copy it now; it will not be shown again.')
            form = forms.CaptureDeviceForm()
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    return _render_capture_devices(request, form, issued_device, issued_token)


def _render_capture_devices(request, form, issued_device=None, issued_token=None):
    now = timezone.now()
    devices = _paginate(request, selectors.capture_devices())
    for device in devices:
        device.expired = device.is_expired(now)
    context = _base_context(request)
    context.update(_pagination_context(request, devices))
    context.update(
        {
            'form': form,
            'renew_form': forms.CaptureDeviceRenewForm(),
            'devices': devices,
            'pending_review_count': selectors.pending_review_count(request.user),
            'issued_device': issued_device,
            'issued_token': issued_token,
        }
    )
    return render(request, 'assets/capture_device_list.html', context)


@login_required(login_url='/home/')
@require_POST
def capture_device_renew(request, device_id):
    _require_manage(request)
    device = get_object_or_404(CaptureDevice.objects.select_related('user'), pk=device_id)
    renew_form = forms.CaptureDeviceRenewForm(request.POST)
    if not renew_form.is_valid():
        messages.error(request, 'Select a valid token expiry.')
        return redirect('assets:capture_device_list')
    try:
        device, token = services.renew_capture_device(
            request.user,
            device,
            expires_in_days=forms.expiry_days(renew_form.cleaned_data['expires_in']),
            request=request,
        )
    except services.AssetServiceError as exc:
        messages.error(request, str(exc))
        return redirect('assets:capture_device_list')
    messages.success(request, 'Capture device token renewed. Copy it now; it will not be shown again.')
    return _render_capture_devices(request, forms.CaptureDeviceForm(), device, token)


@login_required(login_url='/home/')
def capture_script_download(request):
    _require_manage(request)
    script = capture_script.build_capture_script(
        request.build_absolute_uri(reverse('assets:api_capture')),
    )
    response = HttpResponse(script, content_type='application/octet-stream')
    response['Content-Disposition'] = 'attachment; filename="capture-agent.cmd"'
    response['Cache-Control'] = 'no-store'
    return response


@login_required(login_url='/home/')
@require_POST
def capture_device_revoke(request, device_id):
    _require_manage(request)
    device = get_object_or_404(CaptureDevice, pk=device_id)
    try:
        services.revoke_capture_device(request.user, device, request=request)
        messages.success(request, 'Capture device token revoked.')
    except services.AssetServiceError as exc:
        messages.error(request, str(exc))
    return redirect('assets:capture_device_list')


@login_required(login_url='/home/')
def uniform_list(request):
    if not permissions.can_view_assets(request.user):
        raise PermissionDenied('You do not have permission to view asset inventory.')
    status = request.GET.get('status') or None
    search = request.GET.get('search') or None
    uniforms = _paginate(
        request,
        selectors.uniform_asset_list_for_user(
            request.user,
            status=status,
            search=search,
        ),
    )
    context = _base_context(request)
    context.update(_pagination_context(request, uniforms))
    context.update(
        {
            'uniforms': uniforms,
            'status_choices': Asset._meta.get_field('status').choices,
            'selected_status': status,
            'search': search or '',
            'can_manage': permissions.can_manage_assets(request.user),
            'can_assign': permissions.can_assign_assets(request.user),
        }
    )
    return render(request, 'assets/uniform_list.html', context)


@login_required(login_url='/home/')
def uniform_create(request):
    _require_manage(request)
    can_manage_cost = permissions.can_view_cost(request.user)
    form = forms.UniformUnitForm(
        request.POST or None,
        can_manage_cost=can_manage_cost,
    )
    if request.method == 'POST' and form.is_valid():
        try:
            asset = services.create_uniform_unit(request.user, form.cleaned_data, request=request)
            messages.success(request, 'Uniform unit created.')
            return redirect('assets:asset_detail', asset_id=asset.pk)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update(
        {
            'form': form,
            'title': 'New Uniform Unit',
            'can_view_cost': can_manage_cost,
            'cancel_url': reverse('assets:uniform_list'),
        }
    )
    return render(request, 'assets/asset_form.html', context)


@login_required(login_url='/home/')
def uniform_replace(request, assignment_id):
    _require_assign(request)
    assignment = get_object_or_404(
        AssetAssignment.objects.select_related(
            'asset',
            'asset__category',
            'employee',
            'location',
        ),
        pk=assignment_id,
    )
    if assignment.asset.category.kind != 'uniform':
        raise Http404('This assignment does not belong to a uniform unit.')
    if not permissions.can_access_location(request.user, assignment.location):
        raise PermissionDenied('You do not have permission to replace this uniform.')
    form = forms.UniformReplacementForm(
        request.POST or None,
        assignment=assignment,
    )
    if request.method == 'POST' and form.is_valid():
        try:
            new_assignment = services.replace_uniform(
                request.user,
                assignment,
                form.cleaned_data['new_uniform'],
                form.cleaned_data['reason'],
                observations=form.cleaned_data.get('observations'),
                request=request,
            )
            messages.success(request, 'Uniform replaced.')
            return redirect('assets:asset_detail', asset_id=new_assignment.asset_id)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update(
        {
            'form': form,
            'assignment': assignment,
            'title': 'Replace Uniform',
        }
    )
    return render(request, 'assets/uniform_replace_form.html', context)


@login_required(login_url='/home/')
def vehicle_list(request):
    if not permissions.can_view_assets(request.user):
        raise PermissionDenied('You do not have permission to view asset inventory.')
    status = request.GET.get('status') or None
    search = request.GET.get('search') or None
    due = request.GET.get('due') or None
    due_days = int(due) if due and due.isdigit() else None
    vehicles = _paginate(
        request,
        selectors.vehicle_asset_list_for_user(
            request.user,
            status=status,
            search=search,
            due_days=due_days,
        ),
    )
    for vehicle in vehicles:
        vehicle.document_alerts = selectors.vehicle_document_alerts(vehicle.vehicle_detail)
    context = _base_context(request)
    context.update(_pagination_context(request, vehicles))
    context.update(
        {
            'vehicles': vehicles,
            'status_choices': Asset._meta.get_field('status').choices,
            'selected_status': status,
            'selected_due': due,
            'search': search or '',
            'due_options': (30, 60, 90),
            'can_manage': permissions.can_manage_assets(request.user),
            'can_assign': permissions.can_assign_assets(request.user),
        }
    )
    return render(request, 'assets/vehicle_list.html', context)


@login_required(login_url='/home/')
def vehicle_create(request):
    _require_manage(request)
    can_manage_cost = permissions.can_view_cost(request.user)
    form = forms.VehicleCreateForm(
        request.POST or None,
        can_manage_cost=can_manage_cost,
    )
    if request.method == 'POST' and form.is_valid():
        try:
            asset = services.create_vehicle(request.user, form.cleaned_data, request=request)
            messages.success(request, 'Vehicle created.')
            return redirect('assets:asset_detail', asset_id=asset.pk)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update(
        {
            'form': form,
            'title': 'New Vehicle',
            'can_view_cost': can_manage_cost,
            'cancel_url': reverse('assets:vehicle_list'),
        }
    )
    return render(request, 'assets/asset_form.html', context)


def _vehicle_initial(detail):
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


@login_required(login_url='/home/')
def vehicle_update(request, asset_id):
    _require_manage(request)
    asset = selectors.asset_detail_for_user(request.user, asset_id)
    if not asset:
        if Asset.objects.filter(pk=asset_id).exists():
            raise PermissionDenied('You do not have permission to view this asset.')
        raise Http404('Asset not found.')
    if asset.category.kind != 'vehicle' or not hasattr(asset, 'vehicle_detail'):
        raise Http404('Vehicle sheets are only available for vehicles.')
    detail = asset.vehicle_detail
    form = forms.VehicleForm(request.POST or None, initial=_vehicle_initial(detail))
    if request.method == 'POST' and form.is_valid():
        try:
            services.update_vehicle(request.user, asset, form.cleaned_data, request=request)
            messages.success(request, 'Vehicle sheet updated.')
            return redirect('assets:asset_detail', asset_id=asset.pk)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update(
        {
            'form': form,
            'asset': asset,
            'title': 'Edit Vehicle Sheet',
        }
    )
    return render(request, 'assets/asset_form.html', context)


@login_required(login_url='/home/')
def vehicle_assign(request, asset_id):
    _require_assign(request)
    asset = get_object_or_404(
        Asset.objects.select_related('category', 'current_warehouse'),
        pk=asset_id,
    )
    if asset.category.kind != 'vehicle' or not hasattr(asset, 'vehicle_detail'):
        raise Http404('Vehicle assignments are only available for vehicles.')
    if not selectors.can_view_asset(request.user, asset):
        raise PermissionDenied('You do not have permission to assign this vehicle.')
    employee = permissions.get_employee(request.user)
    manager_location = None
    if permissions.is_manager(request.user):
        manager_location = employee.Location if employee else None
    form = forms.VehicleAssignForm(
        request.POST or None,
        asset=asset,
        manager_location=manager_location,
    )
    if request.method == 'POST' and form.is_valid():
        try:
            services.assign_vehicle(
                request.user,
                asset,
                form.cleaned_data['employee'],
                form.cleaned_data['location'],
                initial_mileage=form.cleaned_data['initial_mileage'],
                assigned_at=form.cleaned_data['assigned_at'],
                observations=form.cleaned_data.get('observations'),
                request=request,
            )
            messages.success(request, 'Vehicle assigned.')
            return redirect('assets:asset_detail', asset_id=asset.pk)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'asset': asset, 'title': 'Assign Vehicle'})
    return render(request, 'assets/assignment_form.html', context)


@login_required(login_url='/home/')
def vehicle_return(request, assignment_id):
    _require_assign(request)
    assignment = get_object_or_404(
        AssetAssignment.objects.select_related(
            'asset',
            'asset__category',
            'employee',
            'location',
        ),
        pk=assignment_id,
    )
    if assignment.asset.category.kind != 'vehicle':
        raise Http404('Vehicle returns are only available for vehicles.')
    if not permissions.can_access_location(request.user, assignment.location):
        raise PermissionDenied('You do not have permission to return this vehicle.')
    form = forms.VehicleReturnForm(
        request.POST or None,
        asset=assignment.asset,
        can_discontinue=permissions.can_manage_assets(request.user),
    )
    if request.method == 'POST' and form.is_valid():
        try:
            services.return_vehicle(
                request.user,
                assignment,
                form.cleaned_data['reason'],
                form.cleaned_data['final_mileage'],
                returned_at=form.cleaned_data['returned_at'],
                final_status=form.cleaned_data['final_status'],
                destination_warehouse=form.cleaned_data.get('destination_warehouse'),
                request=request,
            )
            messages.success(request, 'Vehicle returned.')
            return redirect('assets:assignment_list')
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'assignment': assignment, 'title': 'Return Vehicle'})
    return render(request, 'assets/return_form.html', context)


def _require_consumable_view(request):
    if not permissions.can_view_consumables(request.user):
        raise PermissionDenied('You do not have permission to view consumables.')


def _require_consumable_operate(request):
    if not permissions.can_operate_consumables(request.user):
        raise PermissionDenied('You do not have permission to operate consumable stock.')


def _require_consumable_manage(request):
    if not permissions.can_manage_catalog(request.user):
        raise PermissionDenied('You do not have permission to manage consumable catalogs.')


def _manager_location(user):
    if not permissions.is_manager(user):
        return None
    employee = permissions.get_employee(user)
    return employee.Location if employee else None


def _visible_projects(user):
    projects = (
        workOrder.objects.filter(
            Q(pk__in=ConsumableLot.objects.values('project_id'))
            | Q(pk__in=ConsumableMovement.objects.values('project_id'))
        )
        .only('id', 'workOrderId', 'Location_id')
        .order_by('workOrderId', 'id')
    )
    if permissions.is_admin(user):
        return projects
    employee = permissions.get_employee(user)
    if employee and employee.Location_id:
        return projects.filter(Location=employee.Location)
    return projects.none()


@login_required(login_url='/home/')
def provider_list(request):
    _require_consumable_manage(request)
    providers = _paginate(request, selectors.provider_list(include_inactive=True))
    context = _base_context(request)
    context.update(_pagination_context(request, providers))
    context['providers'] = providers
    return render(request, 'assets/provider_list.html', context)


@login_required(login_url='/home/')
def provider_create(request):
    _require_consumable_manage(request)
    form = forms.ProviderForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            services.create_provider(request.user, form.cleaned_data, request=request)
            messages.success(request, 'Provider created.')
            return redirect('assets:provider_list')
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'title': 'New Provider'})
    return render(request, 'assets/provider_form.html', context)


@login_required(login_url='/home/')
def provider_update(request, provider_id):
    _require_consumable_manage(request)
    provider = get_object_or_404(Provider, pk=provider_id)
    form = forms.ProviderForm(request.POST or None, instance=provider)
    if request.method == 'POST' and form.is_valid():
        try:
            stored_provider = Provider.objects.get(pk=provider.pk)
            services.update_provider(request.user, stored_provider, form.cleaned_data, request=request)
            messages.success(request, 'Provider updated.')
            return redirect('assets:provider_list')
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'provider': provider, 'title': 'Edit Provider'})
    return render(request, 'assets/provider_form.html', context)


@login_required(login_url='/home/')
@require_POST
def provider_toggle(request, provider_id):
    _require_consumable_manage(request)
    provider = get_object_or_404(Provider, pk=provider_id)
    try:
        services.toggle_provider(request.user, provider, request=request)
        messages.success(request, 'Provider status updated.')
    except services.AssetServiceError as exc:
        messages.error(request, str(exc))
    return redirect('assets:provider_list')


@login_required(login_url='/home/')
def consumable_material_list(request):
    _require_consumable_manage(request)
    materials = _paginate(
        request,
        selectors.consumable_material_list(include_inactive=True),
    )
    context = _base_context(request)
    context.update(_pagination_context(request, materials))
    context['materials'] = materials
    return render(request, 'assets/consumable_material_list.html', context)


@login_required(login_url='/home/')
def consumable_material_create(request):
    _require_consumable_manage(request)
    form = forms.ConsumableMaterialForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            services.create_consumable_material(
                request.user,
                form.cleaned_data,
                request=request,
            )
            messages.success(request, 'Consumable material created.')
            return redirect('assets:consumable_material_list')
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'title': 'New Consumable Material'})
    return render(request, 'assets/consumable_material_form.html', context)


@login_required(login_url='/home/')
def consumable_material_update(request, material_id):
    _require_consumable_manage(request)
    material = get_object_or_404(ConsumableMaterial, pk=material_id)
    form = forms.ConsumableMaterialForm(request.POST or None, instance=material)
    if request.method == 'POST' and form.is_valid():
        try:
            stored_material = ConsumableMaterial.objects.get(pk=material.pk)
            services.update_consumable_material(
                request.user,
                stored_material,
                form.cleaned_data,
                request=request,
            )
            messages.success(request, 'Consumable material updated.')
            return redirect('assets:consumable_material_list')
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'material': material, 'title': 'Edit Consumable Material'})
    return render(request, 'assets/consumable_material_form.html', context)


@login_required(login_url='/home/')
@require_POST
def consumable_material_toggle(request, material_id):
    _require_consumable_manage(request)
    material = get_object_or_404(ConsumableMaterial, pk=material_id)
    try:
        services.toggle_consumable_material(request.user, material, request=request)
        messages.success(request, 'Consumable material status updated.')
    except services.AssetServiceError as exc:
        messages.error(request, str(exc))
    return redirect('assets:consumable_material_list')


def _consumable_lot_filters(request):
    return {
        'material': request.GET.get('material') or None,
        'warehouse': request.GET.get('warehouse') or None,
        'provider': request.GET.get('provider') or None,
        'project': request.GET.get('project') or None,
        'search': request.GET.get('search') or None,
        'low_stock': request.GET.get('low_stock') == '1',
    }


@login_required(login_url='/home/')
def consumable_lot_list(request):
    _require_consumable_view(request)
    filters = _consumable_lot_filters(request)
    lots = _paginate(
        request,
        selectors.consumable_lot_list_for_user(request.user, **filters),
    )
    for lot in lots:
        lot.is_low_stock = lot.quantity_on_hand <= lot.material.minimum_stock
    context = _base_context(request)
    context.update(_pagination_context(request, lots))
    context.update(
        {
            'lots': lots,
            'filters': filters,
            'materials': selectors.consumable_material_list(include_inactive=True),
            'warehouses': selectors.warehouse_list(),
            'providers': selectors.provider_list(include_inactive=True),
            'projects': _visible_projects(request.user),
            'can_operate': permissions.can_operate_consumables(request.user),
            'can_manage_catalog': permissions.can_manage_catalog(request.user),
            'can_view_cost': permissions.can_view_cost(request.user),
            'low_stock_count': selectors.low_stock_consumable_lots(request.user).count(),
        }
    )
    return render(request, 'assets/consumable_lot_list.html', context)


@login_required(login_url='/home/')
def consumable_lot_detail(request, lot_id):
    _require_consumable_view(request)
    lot = (
        selectors.consumable_lot_queryset(request.user)
        .filter(pk=lot_id)
        .first()
    )
    if not lot:
        if ConsumableLot.objects.filter(pk=lot_id).exists():
            raise PermissionDenied('You do not have permission to view this lot.')
        raise Http404('Consumable lot not found.')
    movements = _paginate(request, selectors.consumable_movements_for_lot(lot))
    context = _base_context(request)
    context.update(_pagination_context(request, movements))
    context.update(
        {
            'lot': lot,
            'movements': movements,
            'can_operate': permissions.can_operate_consumables(request.user),
            'can_view_cost': permissions.can_view_cost(request.user),
            'is_low_stock': lot.quantity_on_hand <= lot.material.minimum_stock,
        }
    )
    return render(request, 'assets/consumable_lot_detail.html', context)


@login_required(login_url='/home/')
def consumable_receive(request):
    _require_consumable_operate(request)
    can_manage_cost = permissions.can_view_cost(request.user)
    form = forms.ConsumableReceiptForm(
        request.POST or None,
        can_manage_cost=can_manage_cost,
        manager_location=_manager_location(request.user),
    )
    if request.method == 'POST' and form.is_valid():
        try:
            lot = services.receive_consumable(request.user, form.cleaned_data, request=request)
            messages.success(request, 'Consumable stock received.')
            return redirect('assets:consumable_lot_detail', lot_id=lot.pk)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update(
        {
            'form': form,
            'title': 'Receive Consumables',
            'can_view_cost': can_manage_cost,
            'cancel_url': reverse('assets:consumable_lot_list'),
        }
    )
    return render(request, 'assets/consumable_operation_form.html', context)


@login_required(login_url='/home/')
def consumable_project_search(request):
    _require_consumable_operate(request)
    orders = selectors.search_work_orders(
        request.GET.get('q'),
        location=_manager_location(request.user),
    )
    return JsonResponse(
        {'results': [{'id': order.pk, 'label': forms.work_order_label(order)} for order in orders]}
    )


@login_required(login_url='/home/')
def consumable_consume(request, lot_id):
    _require_consumable_operate(request)
    lot = selectors.consumable_lot_queryset(request.user).filter(pk=lot_id).first()
    if not lot:
        if ConsumableLot.objects.filter(pk=lot_id).exists():
            raise PermissionDenied('You do not have permission to operate this lot.')
        raise Http404('Consumable lot not found.')
    form = forms.ConsumableConsumptionForm(
        request.POST or None,
        lot=lot,
        manager_location=_manager_location(request.user),
    )
    if request.method == 'POST' and form.is_valid():
        try:
            services.consume_consumable(
                request.user,
                lot,
                form.cleaned_data['quantity'],
                form.cleaned_data['project'],
                form.cleaned_data['employee'],
                movement_date=form.cleaned_data['movement_date'],
                notes=form.cleaned_data.get('notes'),
                request=request,
            )
            messages.success(request, 'Consumable stock consumed.')
            return redirect('assets:consumable_lot_detail', lot_id=lot.pk)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'lot': lot, 'title': 'Consume Consumables'})
    return render(request, 'assets/consumable_operation_form.html', context)


@login_required(login_url='/home/')
def consumable_return(request, lot_id):
    _require_consumable_operate(request)
    lot = selectors.consumable_lot_queryset(request.user).filter(pk=lot_id).first()
    if not lot:
        if ConsumableLot.objects.filter(pk=lot_id).exists():
            raise PermissionDenied('You do not have permission to operate this lot.')
        raise Http404('Consumable lot not found.')
    form = forms.ConsumableReturnForm(
        request.POST or None,
        lot=lot,
        manager_location=_manager_location(request.user),
    )
    if request.method == 'POST' and form.is_valid():
        try:
            services.return_consumable(
                request.user,
                lot,
                form.cleaned_data['quantity'],
                project=form.cleaned_data.get('project'),
                employee=form.cleaned_data.get('employee'),
                movement_date=form.cleaned_data['movement_date'],
                notes=form.cleaned_data.get('notes'),
                request=request,
            )
            messages.success(request, 'Consumable stock returned.')
            return redirect('assets:consumable_lot_detail', lot_id=lot.pk)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'lot': lot, 'title': 'Return Consumables'})
    return render(request, 'assets/consumable_operation_form.html', context)


@login_required(login_url='/home/')
def consumable_adjust(request, lot_id):
    _require_consumable_operate(request)
    lot = selectors.consumable_lot_queryset(request.user).filter(pk=lot_id).first()
    if not lot:
        if ConsumableLot.objects.filter(pk=lot_id).exists():
            raise PermissionDenied('You do not have permission to operate this lot.')
        raise Http404('Consumable lot not found.')
    form = forms.ConsumableAdjustmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            services.adjust_consumable(
                request.user,
                lot,
                form.cleaned_data['quantity'],
                form.cleaned_data['direction'],
                form.cleaned_data['reason'],
                movement_date=form.cleaned_data['movement_date'],
                notes=form.cleaned_data.get('notes'),
                request=request,
            )
            messages.success(request, 'Consumable stock adjusted.')
            return redirect('assets:consumable_lot_detail', lot_id=lot.pk)
        except services.AssetServiceError as exc:
            form.add_error(None, str(exc))
    context = _base_context(request)
    context.update({'form': form, 'lot': lot, 'title': 'Adjust Consumable Stock'})
    return render(request, 'assets/consumable_operation_form.html', context)


def _consumable_report_filters(request):
    date_from = parse_date(request.GET.get('date_from') or '')
    date_to = parse_date(request.GET.get('date_to') or '')
    return {
        'movement_type': request.GET.get('movement_type') or None,
        'material': request.GET.get('material') or None,
        'project': request.GET.get('project') or None,
        'date_from': date_from,
        'date_to': date_to,
    }


def _consumable_report_context(request):
    filters = _consumable_report_filters(request)
    movements = list(
        selectors.consumable_movement_list_for_user(request.user, **filters)
    )
    totals = {}
    for movement in movements:
        totals[movement.movement_type] = (
            totals.get(movement.movement_type, 0) + movement.quantity
        )
    return filters, movements, totals


@login_required(login_url='/home/')
def consumable_report(request):
    _require_consumable_view(request)
    filters, movements, totals = _consumable_report_context(request)
    page = _paginate(request, movements)
    context = _base_context(request)
    context.update(_pagination_context(request, page))
    context.update(
        {
            'movements': page,
            'totals': totals,
            'filters': filters,
            'materials': selectors.consumable_material_list(include_inactive=True),
            'projects': _visible_projects(request.user),
            'movement_types': (
                ('receipt', 'Receipt'),
                ('consumption', 'Consumption'),
                ('return', 'Return'),
                ('adjustment', 'Adjustment'),
            ),
        }
    )
    return render(request, 'assets/consumable_report.html', context)


@login_required(login_url='/home/')
def consumable_reconciliation(request):
    _require_consumable_view(request)
    filters = _consumable_lot_filters(request)
    mismatch_only = request.GET.get('mismatch') == '1'
    rows = []
    mismatch_count = 0
    for lot in selectors.consumable_reconciliation_for_user(request.user, **filters):
        expected = (
            lot.received_total
            + lot.returned_total
            + lot.adjustment_increase_total
            - lot.consumed_total
            - lot.adjustment_decrease_total
        )
        lot.expected_on_hand = expected
        lot.reconciliation_difference = lot.quantity_on_hand - expected
        lot.is_reconciled = lot.reconciliation_difference == 0
        if not lot.is_reconciled:
            mismatch_count += 1
        if not mismatch_only or not lot.is_reconciled:
            rows.append(lot)
    page = _paginate(request, rows)
    context = _base_context(request)
    context.update(_pagination_context(request, page))
    context.update(
        {
            'lots': page,
            'filters': filters,
            'mismatch_only': mismatch_only,
            'mismatch_count': mismatch_count,
            'materials': selectors.consumable_material_list(include_inactive=True),
            'warehouses': selectors.warehouse_list(),
            'providers': selectors.provider_list(include_inactive=True),
            'projects': _visible_projects(request.user),
        }
    )
    return render(request, 'assets/consumable_reconciliation.html', context)


@login_required(login_url='/home/')
def consumable_lot_export(request):
    _require_consumable_view(request)
    filters = _consumable_lot_filters(request)
    lots = selectors.consumable_lot_list_for_user(request.user, **filters)
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = (
        f'attachment; filename="{reports.report_filename(prefix="consumable-stock")}"'
    )
    return reports.write_consumable_stock_csv(response, request.user, lots)


@login_required(login_url='/home/')
def consumable_lot_export_excel(request):
    _require_consumable_view(request)
    filters = _consumable_lot_filters(request)
    lots = selectors.consumable_lot_list_for_user(request.user, **filters)
    response = HttpResponse(content_type='application/vnd.ms-excel')
    response['Content-Disposition'] = (
        f'attachment; filename="{reports.report_filename(prefix="consumable-stock", extension="xls")}"'
    )
    return reports.write_consumable_stock_excel(response, request.user, lots)


@login_required(login_url='/home/')
def consumable_lot_export_pdf(request):
    _require_consumable_view(request)
    filters = _consumable_lot_filters(request)
    lots = selectors.consumable_lot_list_for_user(request.user, **filters)
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="{reports.report_filename(prefix="consumable-stock", extension="pdf")}"'
    )
    return reports.write_consumable_stock_pdf(response, request.user, lots)


@login_required(login_url='/home/')
def consumable_report_export(request):
    _require_consumable_view(request)
    _, movements, _ = _consumable_report_context(request)
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = (
        f'attachment; filename="{reports.report_filename(prefix="consumable-movements")}"'
    )
    return reports.write_consumable_movement_csv(response, movements)


@login_required(login_url='/home/')
def consumable_report_export_excel(request):
    _require_consumable_view(request)
    _, movements, _ = _consumable_report_context(request)
    response = HttpResponse(content_type='application/vnd.ms-excel')
    response['Content-Disposition'] = (
        f'attachment; filename="{reports.report_filename(prefix="consumable-movements", extension="xls")}"'
    )
    return reports.write_consumable_movement_excel(response, movements)


@login_required(login_url='/home/')
def consumable_report_export_pdf(request):
    _require_consumable_view(request)
    _, movements, _ = _consumable_report_context(request)
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="{reports.report_filename(prefix="consumable-movements", extension="pdf")}"'
    )
    return reports.write_consumable_movement_pdf(response, movements)
