from datetime import datetime
from django.contrib import admin
from django.urls import path, include
from django.contrib.auth.views import LoginView, LogoutView
from authentication import forms, views
from authentication import views as viewHome
from workOrder import views
from django.conf.urls.static import static
from django.conf import settings

urlpatterns = [
    path('admin/', admin.site.urls),
    path('upload/',views.simple_upload),
    path('upload_payroll/',views.upload_payroll),
    
    ## URL's for Work Order
    path('upload_invoice/<int:order_id>/', views.upload_invoice, name='upload_invoice'),
    path('order_list/',views.listOrders),
    path('order_detail/<id>/<isSupervisor>',views.order_detail, name='order_detail'), 
    path('order_list_location/<str:userID>',views.order_list_location),
    path('order_list_sup/',views.order_list_sup),
    path('create_order/',views.create_order),
    path('order/<str:orderID>',views.order),
    path('delete_order/<str:id>',views.delete_order),
    path('order_supervisor/<str:orderID>',views.order_supervisor),
    path('deleted_order_list/',views.DeletedlistOrders),
    path('deleted_order_detail/<id>',views.deleted_order_detail), 
    path('restore_delete_order/<str:id>',views.restore_delete_order),
    path('restore_delete_internal_po/<str:id>',views.restore_delete_internal_po),


    path('truncateData/',views.truncateData),
    path('updateDupOrder/<str:pID>/<str:dupID>',views.updateDupOrder),
    path('insertDupOrder/<str:dupID>',views.insertDupOrder),
    path('deleteDupOrder/<str:pID>',views.deleteDupOrder),
    path('duplicate_order_list/',views.duplicatelistOrders),
    path('checkOrder/<str:pID>',views.checkOrder),
    path('location/',views.create_location),
    path('location_list/',views.location_list),
    path('update_location/<id>',views.update_location),
    path('employee_list/',views.employee_list),
    path('create_employee/',views.create_employee),
    path('update_employee/<id>',views.update_employee),
    path('link_order_list/<id>',views.linkOrderList),
    path('link_order/<id>/<manualid>',views.linkOrder),
    path('updateLinkOrder/<id>/<manualid>',views.updateLinkOrder),
    path('item_list/',views.item_list),
    path('create_item/',views.create_item),
    path('update_item/<id>',views.update_item),
    path('delete_item/<id>',views.delete_item),
    path('item_price/<id>',views.item_price),
    path('create_item_price/<id>',views.create_item_price),
    path('update_item_price/<id>',views.update_item_price),
    path('po_list/<id>',views.po_list),
    path('deleted_internal_po_list/',views.deleted_internal_po_list),
    path('internal_po_list/',views.internal_po_list),
    path('get_internal_po_list/<estatus>/<woEstatus>/<poNumber>/<pid>',views.get_internal_po_list),
    path('update_po/<id>/<woID>/<selectedvs>',views.update_po),
    path('update_deleted_po/<id>/<woID>/<selectedvs>',views.update_deleted_po),
    path('unlink_po/<id>/<woID>',views.unlink_po),
    path('delete_po/<id>/<woID>',views.delete_po),
    path('create_po/<id>/<selectedvs>',views.create_po),
    # Validate Invoices
    path('validate_invoices/', views.validate_invoices, name='validate_invoices'),
    path('add_internalPO_to_estimate/<poID>/<woID>/<estimateID>',views.add_internalPO_to_estimate),
    path('add_hours_to_estimate/<woID>/<estimateID>',views.add_hours_to_estimate),
    path('estimate_preview/<id>/<estimateID>',views.estimate_preview),
    path('download_estimate_preview/<id>/<estimateID>',views.download_estimate_preview),
    path('partial_estimate/<id>/<isPartial>/<Status>/<addressID>',views.partial_estimate),
    path('invoice_preview/<id>/<invoiceID>',views.invoice_preview),
    path('estimate/<id>/<estimateID>',views.estimate),
    path('invoice/<id>/<invoiceID>',views.invoice),
    path('upload_item/',views.upload_item),
    path('upload_item_price/',views.upload_item_price),
    path('upload_employees/',views.upload_employee),
    path('period_list/',views.period_list),
    path('location_period_list/<id>',views.location_period_list),    
    path('orders_payroll/<dailyID>/<LocID>',views.orders_payroll, name="orders_payroll"),   
    path('vendor_subcontractor_list/<woID>/<tipoOp>/<id>',views.vendor_subcontractor_list),  
    path('payroll/<perID>/<dID>/<crewID>/<LocID>',views.payroll),
    path('payroll_audit/<id>',views.payroll_audit),
    path('payroll_audit_delete/<perID>/<LocID>/<dID>',views.payroll_audit_delete),
    path('update_order_daily/<woID>/<dailyID>/<LocID>',views.update_order_daily),
    path('create_daily/<pID>/<dID>/<LocID>',views.create_daily),
    path('update_daily/<daily>',views.update_daily),

     path('get_daily_status/<int:daily_id>', views.get_daily_status, name='get_daily_status'),
    path('update_daily_status/<int:daily_id>', views.update_daily_status, name='update_daily_status'),

    path('create_daily_emp/<id>/<LocID>',views.create_daily_emp),
    path('update_daily_emp/<id>/<LocID>',views.update_daily_emp),
    path('delete_daily_emp/<id>/<LocID>',views.delete_daily_emp),
    path('create_daily_item/<id>/<LocID>',views.create_daily_item),
    path('update_daily_item/<id>/<LocID>',views.update_daily_item),
    path('delete_daily_item/<id>/<LocID>',views.delete_daily_item),
    
    # Daily Docs
    path('delete_daily_docs/<id>/<LocID>',views.delete_daily_docs),
    path('create_daily_docs/<id>/<LocID>/<docType>', views.BulkUploadView.as_view(), name='bulk-upload-web'),
    path('record_daily_pdf_download/<daily_id>',views.record_daily_pdf_download),


    path('upload_daily/<id>/<LocID>',views.upload_daily),
    path('recap/<perID>',views.recap),
    # Actualizado: 2026-08-05 - Vistas migradas de SMTP a API Brevo
    path('send_recap/<perID>',views.send_recap_brevo),
    path('send_recap_emp/<perID>/<empID>',views.send_recap_emp_brevo),
    path('get_summary/<perID>',views.get_summary),
    path('update_sup_daily/<id>/<woid>',views.update_sup_daily),
    path('delete_daily/<id>/<LocID>',views.delete_daily),
    path('status_log/<id>/<isSupervisor>',views.status_log),
    path('supervisor_approval/<id>',views.supervisor_appoval),
    # **** URL's for Payroll and  Period ****
    path('close_payroll/<id>',views.close_payroll),
    path('open_period/<id>',views.open_period),
    path('payroll_detail/<id>',views.payroll_detail),
    path('get_order_list/<estatus>/<loc>/<pid>/<addR>/<invNumber>/<invAmount>/<invAmountF>/<superV>',views.get_order_list),
    
    
    
    
    path('get_emp_list/',views.get_emp_list),
    path('get_item_list/',views.get_item_list),
    path('vendor_list/',views.vendor_list),
    path('create_vendor/',views.create_vendor),
    path('create_vendor_modal/<woID>/<tipoOP>/<poID>',views.create_vendor_modal),
    path('update_vendor/<id>',views.update_vendor),
    path('subcontractor_list/',views.subcontractor_list),
    path('create_subcontractor/',views.create_subcontractor),
    path('create_subcontractor_modal/<woID>/<tipoOP>/<poID>',views.create_subcontractor_modal),
    path('update_subcontractor/<id>',views.update_subcontractor),
    path('delete_subcontractor/<id>',views.delete_subcontractor),
    path('external_prod_list/<id>',views.external_prod_list),
    path('create_external_prod/<woID>',views.create_external_prod),
    path('get_external_prod/<id>',views.get_external_prod),
    path('update_external_prod/<id>',views.update_external_prod),
    path('remove_external_prod/<id>',views.remove_external_prod),
    path('upload_external_prod/<id>',views.upload_external_prod),
    path('create_ext_prod_item/<id>',views.create_ext_prod_item),
    path('update_ext_prod_item/<id>',views.update_ext_prod_item),
    path('delete_ext_prod_item/<id>',views.delete_ext_prod_item),
    path('authorized_billing_list/<id>',views.authorized_billing_list),
    path('create_authorized_prod_item/<id>/<invoiceID>/<estimateID>',views.create_authorized_prod_item),
    path('update_authorized_prod_item/<id>/<invoiceID>/<estimateID>',views.update_authorized_prod_item),
    path('delete_authorized_prod_item/<id>/<invoiceID>/<estimateID>',views.delete_authorized_prod_item),
    path('delete_hours/<orderID>/<invoiceID>/<estimateID>',views.delete_hours),
    path('comment_authorized_prod_item/<id>',views.comment_authorized_prod_item),
    path('billing_list/<id>/<isRestoring>',views.billing_list),
    path('restore_original_production/<id>',views.restore_original_production),
    
    #Invoice and Estimate URL's
    path('update_invoice/<id>/<invoiceID>',views.update_invoice),    
    path('delete_invoice/<id>/<invoiceID>',views.delete_invoice),        
    path('update_estimate/<id>/<estimateID>',views.update_estimate),
    
    
    path('convert_final_estimate/<id>/<estimateID>',views.convert_final_estimate),
    path('convert_partial_estimate/<id>/<estimateID>',views.convert_partial_estimate),
    path('employee_location_list/<empID>',views.employee_location_list),
    path('create_employee_location/<empID>',views.create_employee_location),
    path('delete_employee_location/<empID>',views.delete_employee_location),
    path('pending_internal_po/<id>/<isPartial>/<isUpdate>',views.pending_internal_po),
    path('select_billing_address/<id>/<isPartial>/<isUpdate>',views.select_billing_address),
    path('billing_address_list/',views.billing_address_list),
    path('create_billing_address/',views.create_billing_address),
    path('update_billing_address/<id>',views.update_billing_address),
    path('production_transfer/<id>/<invoiceID>/<estimateID>',views.production_transfer),
    path('internal_po_transfer/<id>/<invoiceID>/<estimateID>',views.internal_po_transfer),
    path('invoice_daily_report/',views.invoice_daily_report),
    path('invoice_monthly_report/',views.invoice_monthly_report),
    path('payroll_employee_report/<empID>/',views.payroll_employee_report),
    path('get_summary_by_employee/<dateSelected>/<dateSelected2>/<empID>/<LocationID>/<Tipo>', views.get_summary_by_employee),
    path('employee_list_pay_report/',views.employee_list_pay_report),  
    path('get_daily_report/<dateSelected>',views.get_daily_report),
    path('get_monthly_report/<dateSelected>/<dateSelected2>/<status>',views.get_monthly_report),
    path('wo_balance_Report/',views.wo_balance_Report),
    path('get_balance_report/<status>/<location>', views.get_balance_report),
    path('wo_comment_log/<woID>/<isSupervisor>',views.wo_comment_log),
    path('get_wo_comment_log/<id>',views.get_wo_comment_log),
    #Temp URL's
    path('update_item_price_202503/',views.update_item_price_202503),
    path('update_linked_orders/',views.update_linked_orders),
    path('update_pending_invoice/',views.update_pending_invoice),
    path('update_item_payout/',views.update_item_payout),
    path('update_emp_payout/',views.update_emp_payout),
    path('update_estimate_address/<woID>/<addressID>/<estimateID>',views.update_estimate_address),
    path('wo_adjustment/<woID>/<estimateID>',views.wo_adjustment),
    path('update_wo_adjustment/<woID>/<estimateID>',views.update_wo_adjustment),
    path('update_woEstimate_comment/<woID>/<estimateID>',views.update_woEstimate_comment),
    path('list_linked_orders/',views.list_linked_orders),
    path('update_total_invoice/',views.update_total_invoice),
    path('logout/', LogoutView.as_view(next_page='/login/'), name='logout'),
    path('', include('authentication.urls')),
    path('login_audit/',views.login_audit),
    path('home/', include('authentication.urls')),
    path('',
         LoginView.as_view
         (
             template_name='login.html',
             authentication_form=forms.BootstrapAuthenticationForm,
             extra_context={
                 'title': 'Log in',
                 'year': datetime.now().year,
             }
         ),
         name='login'),
         path('login/',viewHome.login),
     path('forgot-password/', viewHome.password_reset_request, name='password_reset'),
     path('forgot-password/<uidb64>/<token>/', viewHome.password_reset_confirm, name='password_reset_confirm'),
     path('forgot-password/complete/', viewHome.password_reset_request, name='password_reset_complete'),
     path('change-password/', viewHome.change_password, name='change_password'),
         # Mobile URLs
        path('mobile/', include('mobile.urls')), 
        # Asset Inventory URLs
        path('assets/', include('assets.urls')),
    ]

handler403 = 'authentication.views.permission_denied'

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,document_root=settings.MEDIA_ROOT, )