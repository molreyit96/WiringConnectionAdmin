from django.utils.functional import SimpleLazyObject

from assets import permissions

MENU_GROUPS = {
    'inventory': {
        'asset_list', 'asset_create', 'asset_detail', 'asset_update', 'asset_move',
        'asset_discontinue', 'asset_photo_add', 'assign_asset', 'asset_inventory_code',
        'uniform_list', 'uniform_create', 'uniform_replace',
        'vehicle_list', 'vehicle_create', 'vehicle_update', 'vehicle_assign', 'vehicle_return',
        'consumable_lot_list', 'consumable_lot_detail', 'consumable_receive', 'consumable_consume',
        'consumable_return', 'consumable_adjust', 'consumable_report',
        'consumable_material_list', 'consumable_material_create', 'consumable_material_update',
    },
    'people': {
        'my_assets', 'cost_manager_list', 'cost_manager_toggle',
        'provider_list', 'provider_create', 'provider_update', 'provider_toggle',
    },
    'operations': {
        'consumable_reconciliation', 'assignment_list', 'assignment_return', 'assignment_reassign',
    },
    'setup': {
        'warehouse_list', 'warehouse_create', 'warehouse_update', 'warehouse_toggle',
        'category_list', 'category_create', 'category_update', 'category_toggle',
        'capture_device_list', 'capture_device_revoke', 'capture_device_renew',
        'inventory_code_settings',
    },
}


def menu_group(resolver_match):
    if not resolver_match or resolver_match.app_name != 'assets':
        return ''
    for group, url_names in MENU_GROUPS.items():
        if resolver_match.url_name in url_names:
            return group
    return ''


def _asset_nav(request):
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated:
        return {}
    return {
        'group': menu_group(getattr(request, 'resolver_match', None)),
        'can_manage': permissions.can_manage_assets(user),
        'can_manage_catalog': permissions.can_manage_catalog(user),
        'can_configure_inventory_code': permissions.can_configure_inventory_code(user),
        'can_view_consumables': permissions.can_view_consumables(user),
        'can_view_reports': permissions.can_view_reports(user),
    }


def asset_nav(request):
    return {'asset_nav': SimpleLazyObject(lambda: _asset_nav(request))}
