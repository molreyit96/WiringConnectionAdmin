from django.utils.functional import SimpleLazyObject

from assets import permissions


def _asset_nav(user):
    if not user or not user.is_authenticated:
        return {}
    return {
        'can_manage': permissions.can_manage_assets(user),
        'can_manage_catalog': permissions.can_manage_catalog(user),
        'can_view_consumables': permissions.can_view_consumables(user),
        'can_view_reports': permissions.can_view_reports(user),
    }


def asset_nav(request):
    user = getattr(request, 'user', None)
    return {'asset_nav': SimpleLazyObject(lambda: _asset_nav(user))}
