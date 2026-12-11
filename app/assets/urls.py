from django.urls import path

from assets import views

app_name = 'assets'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('reports/', views.report_list, name='report_list'),
    path('reports/export/', views.report_export, name='report_export'),
    path('reports/export/excel/', views.report_export_excel, name='report_export_excel'),
    path('reports/export/pdf/', views.report_export_pdf, name='report_export_pdf'),
    path('categories/', views.category_list, name='category_list'),
    path('categories/new/', views.category_create, name='category_create'),
    path('categories/<int:category_id>/edit/', views.category_update, name='category_update'),
    path('categories/<int:category_id>/toggle/', views.category_toggle, name='category_toggle'),
    path('warehouses/', views.warehouse_list, name='warehouse_list'),
    path('warehouses/new/', views.warehouse_create, name='warehouse_create'),
    path('warehouses/<int:warehouse_id>/edit/', views.warehouse_update, name='warehouse_update'),
    path('warehouses/<int:warehouse_id>/toggle/', views.warehouse_toggle, name='warehouse_toggle'),
    path('assets/', views.asset_list, name='asset_list'),
    path('assets/new/', views.asset_create, name='asset_create'),
    path('assets/api/capture/', views.api_capture, name='api_capture'),
    path('assets/<int:asset_id>/', views.asset_detail, name='asset_detail'),
    path('assets/<int:asset_id>/edit/', views.asset_update, name='asset_update'),
    path('assets/<int:asset_id>/photo/', views.asset_photo_add, name='asset_photo_add'),
    path('assets/<int:asset_id>/technical/pdf/', views.asset_technical_pdf, name='asset_technical_pdf'),
    path('assets/<int:asset_id>/move/', views.asset_move, name='asset_move'),
    path('assets/<int:asset_id>/discontinue/', views.asset_discontinue, name='asset_discontinue'),
    path('assets/<int:asset_id>/assign/', views.assign_asset, name='assign_asset'),
    path('assignments/', views.assignment_list, name='assignment_list'),
    path('assignments/<int:assignment_id>/return/', views.assignment_return, name='assignment_return'),
    path('assignments/<int:assignment_id>/reassign/', views.assignment_reassign, name='assignment_reassign'),
    path('my-assets/', views.my_assets, name='my_assets'),
    path('capture-devices/', views.capture_device_list, name='capture_device_list'),
    path('capture-devices/<int:device_id>/revoke/', views.capture_device_revoke, name='capture_device_revoke'),
    path('cost-managers/', views.cost_manager_list, name='cost_manager_list'),
    path('cost-managers/<int:employee_id>/toggle/', views.cost_manager_toggle, name='cost_manager_toggle'),
]
