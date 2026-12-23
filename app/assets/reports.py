import csv
import io
import json
from xml.sax.saxutils import escape

from django.db.models import Prefetch, Q
from django.utils import timezone

from assets import permissions, selectors
from assets.models import Asset, AssetAssignment, AssetCategory, Warehouse


STATUS_VALUES = {value for value, _label in Asset._meta.get_field('status').choices}


def _as_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def clean_filters(params):
    status = (params.get('status') or '').strip()
    if status not in STATUS_VALUES:
        status = ''
    return {
        'category': (params.get('category') or '').strip(),
        'status': status,
        'warehouse': (params.get('warehouse') or '').strip(),
        'employee': (params.get('employee') or '').strip(),
        'location': (params.get('location') or '').strip(),
        'search': (params.get('search') or '').strip(),
    }


def _active_assignment_prefetch():
    return Prefetch(
        'assignments',
        queryset=AssetAssignment.objects.filter(returned_at__isnull=True).select_related(
            'employee',
            'location',
        ),
        to_attr='active_assignment_list',
    )


def asset_report_queryset(user, filters):
    queryset = selectors.report_asset_queryset(user)
    category_id = _as_int(filters.get('category'))
    warehouse_id = _as_int(filters.get('warehouse'))
    employee_id = _as_int(filters.get('employee'))
    location_id = _as_int(filters.get('location'))
    if category_id:
        queryset = queryset.filter(category_id=category_id)
    if filters.get('status'):
        queryset = queryset.filter(status=filters['status'])
    if warehouse_id:
        queryset = queryset.filter(current_warehouse_id=warehouse_id)
    if employee_id:
        queryset = queryset.filter(
            assignments__employee_id=employee_id,
            assignments__returned_at__isnull=True,
        )
    if location_id:
        queryset = queryset.filter(
            assignments__location_id=location_id,
            assignments__returned_at__isnull=True,
        )
    search = filters.get('search')
    if search:
        queryset = queryset.filter(
            Q(name__icontains=search)
            | Q(brand__icontains=search)
            | Q(model__icontains=search)
            | Q(serial_number__icontains=search)
            | Q(inventory_number__icontains=search)
        )
    return queryset.distinct().prefetch_related(_active_assignment_prefetch()).order_by(
        'name',
        'id',
    )


def _row_for_asset(asset, include_cost):
    assignment = asset.active_assignment_list[0] if asset.active_assignment_list else None
    row = {
        'inventory_number': asset.inventory_number or '',
        'name': asset.name,
        'category': asset.category.name,
        'status': asset.get_status_display(),
        'status_code': asset.status,
        'warehouse': asset.current_warehouse.name if asset.current_warehouse else '',
        'serial_number': asset.serial_number or '',
        'brand': asset.brand or '',
        'model': asset.model or '',
        'employee': (
            f'{assignment.employee.first_name} {assignment.employee.last_name}'.strip()
            if assignment
            else ''
        ),
        'location': assignment.location.name if assignment and assignment.location else '',
        'assigned_at': (
            timezone.localtime(assignment.assigned_at).strftime('%Y-%m-%d %H:%M')
            if assignment and assignment.assigned_at
            else ''
        ),
    }
    if include_cost:
        row.update(
            {
                'acquisition_cost': asset.acquisition_cost if asset.acquisition_cost is not None else '',
                'purchase_date': asset.purchase_date.isoformat() if asset.purchase_date else '',
                'supplier': asset.supplier or '',
                'replacement_cost': (
                    asset.replacement_cost if asset.replacement_cost is not None else ''
                ),
            }
        )
    return row


def asset_report_rows(user, queryset):
    include_cost = permissions.can_view_cost(user)
    return [_row_for_asset(asset, include_cost) for asset in queryset]


def asset_report_headers(user):
    headers = [
        'Inventory number',
        'Name',
        'Category',
        'Status',
        'Warehouse',
        'Serial number',
        'Brand',
        'Model',
        'Assigned to',
        'Location',
        'Assigned at',
    ]
    if permissions.can_view_cost(user):
        headers.extend(['Acquisition cost', 'Purchase date', 'Supplier', 'Replacement cost'])
    return headers


def asset_report_csv_rows(user, queryset):
    keys = [
        'inventory_number',
        'name',
        'category',
        'status',
        'warehouse',
        'serial_number',
        'brand',
        'model',
        'employee',
        'location',
        'assigned_at',
    ]
    if permissions.can_view_cost(user):
        keys.extend(['acquisition_cost', 'purchase_date', 'supplier', 'replacement_cost'])
    for row in asset_report_rows(user, queryset):
        yield [row.get(key, '') for key in keys]


def write_asset_report_csv(response, user, queryset):
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(asset_report_headers(user))
    writer.writerows(asset_report_csv_rows(user, queryset))
    return response


def write_asset_report_excel(response, user, queryset):
    import xlwt

    workbook = xlwt.Workbook(encoding='utf-8')
    sheet = workbook.add_sheet('Assets')
    header_style = xlwt.easyxf(
        'font: bold on; pattern: pattern solid, fore_colour gray25; '
        'borders: bottom thin, top thin, left thin, right thin;'
    )
    for column, header in enumerate(asset_report_headers(user)):
        sheet.write(0, column, header, header_style)
        sheet.col(column).width = 4200
    for row_index, values in enumerate(asset_report_csv_rows(user, queryset), start=1):
        for column, value in enumerate(values):
            sheet.write(row_index, column, str(value))
    workbook.save(response)
    return response


def write_asset_report_pdf(response, user, queryset):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        leftMargin=0.3 * inch,
        rightMargin=0.3 * inch,
        topMargin=0.35 * inch,
        bottomMargin=0.35 * inch,
    )
    title_style = ParagraphStyle(
        'AssetReportTitle',
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=14,
        spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        'AssetReportMeta',
        fontName='Helvetica',
        fontSize=7,
        leading=9,
        textColor=colors.grey,
        spaceAfter=6,
    )
    cell_style = ParagraphStyle(
        'AssetReportCell',
        fontName='Helvetica',
        fontSize=5.5,
        leading=6.5,
    )
    header_style = ParagraphStyle(
        'AssetReportHeader',
        parent=cell_style,
        fontName='Helvetica-Bold',
        textColor=colors.black,
    )
    headers = asset_report_headers(user)
    data = [[Paragraph(escape(header), header_style) for header in headers]]
    for values in asset_report_csv_rows(user, queryset):
        data.append([Paragraph(escape(str(value)), cell_style) for value in values])
    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#d9e7f5')),
                ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#9aa7b5')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 2),
                ('RIGHTPADDING', (0, 0), (-1, -1), 2),
                ('TOPPADDING', (0, 0), (-1, -1), 1.5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
            ]
        )
    )
    story = [
        Paragraph('Asset Report', title_style),
        Paragraph(
            f'Generated {timezone.localtime().strftime("%Y-%m-%d %H:%M")} - {len(data) - 1} asset(s)',
            meta_style,
        ),
        table,
    ]
    document.build(story)
    response.write(buffer.getvalue())
    return response


def consumable_stock_headers(user):
    headers = [
        'Material',
        'Material code',
        'Lot',
        'Warehouse',
        'Provider',
        'Project',
        'On hand',
        'Minimum stock',
        'Unit',
        'Status',
    ]
    if permissions.can_view_cost(user):
        headers.append('Unit cost')
    return headers


def consumable_stock_rows(user, lots):
    include_cost = permissions.can_view_cost(user)
    for lot in lots:
        row = [
            lot.material.name,
            lot.material.code,
            lot.lot_code,
            lot.warehouse.name,
            lot.provider.name,
            lot.project.workOrderId if lot.project else '',
            lot.quantity_on_hand,
            lot.material.minimum_stock,
            lot.material.unit_of_measure,
            'Low' if lot.quantity_on_hand <= lot.material.minimum_stock else 'OK',
        ]
        if include_cost:
            row.append(lot.unit_cost if lot.unit_cost is not None else '')
        yield row


def consumable_movement_headers():
    return [
        'Date',
        'Type',
        'Material',
        'Lot',
        'Warehouse',
        'Provider',
        'Project',
        'Employee',
        'Quantity',
        'Unit',
        'Notes',
    ]


def consumable_movement_rows(movements):
    for movement in movements:
        yield [
            movement.movement_date,
            movement.get_movement_type_display(),
            movement.material.name,
            movement.lot.lot_code,
            movement.lot.warehouse.name,
            movement.provider.name if movement.provider else '',
            movement.project.workOrderId if movement.project else '',
            str(movement.employee) if movement.employee else '',
            movement.quantity,
            movement.material.unit_of_measure,
            movement.notes or '',
        ]


def write_consumable_stock_csv(response, user, lots):
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(consumable_stock_headers(user))
    writer.writerows(consumable_stock_rows(user, lots))
    return response


def write_consumable_stock_excel(response, user, lots):
    return _write_table_excel(
        response,
        'Consumable stock',
        consumable_stock_headers(user),
        consumable_stock_rows(user, lots),
    )


def write_consumable_stock_pdf(response, user, lots):
    rows = list(consumable_stock_rows(user, lots))
    return _write_table_pdf(
        response,
        'Consumable Stock',
        f'Generated {timezone.localtime().strftime("%Y-%m-%d %H:%M")} - {len(rows)} lot(s)',
        consumable_stock_headers(user),
        rows,
    )


def write_consumable_movement_csv(response, movements):
    writer = csv.writer(response)
    writer.writerow(consumable_movement_headers())
    writer.writerows(consumable_movement_rows(movements))
    return response


def write_consumable_movement_excel(response, movements):
    return _write_table_excel(
        response,
        'Consumable movements',
        consumable_movement_headers(),
        consumable_movement_rows(movements),
    )


def write_consumable_movement_pdf(response, movements):
    rows = list(consumable_movement_rows(movements))
    return _write_table_pdf(
        response,
        'Consumable Movement Report',
        f'Generated {timezone.localtime().strftime("%Y-%m-%d %H:%M")} - {len(rows)} movement(s)',
        consumable_movement_headers(),
        rows,
    )


def _write_table_excel(response, sheet_name, headers, rows):
    import xlwt

    workbook = xlwt.Workbook(encoding='utf-8')
    sheet = workbook.add_sheet(sheet_name[:31])
    header_style = xlwt.easyxf(
        'font: bold on; pattern: pattern solid, fore_colour gray25; '
        'borders: bottom thin, top thin, left thin, right thin;'
    )
    for column, header in enumerate(headers):
        sheet.write(0, column, header, header_style)
        sheet.col(column).width = 4200
    for row_index, values in enumerate(rows, start=1):
        for column, value in enumerate(values):
            sheet.write(row_index, column, str(value))
    workbook.save(response)
    return response


def _write_table_pdf(response, title, meta, headers, rows):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        leftMargin=0.3 * inch,
        rightMargin=0.3 * inch,
        topMargin=0.35 * inch,
        bottomMargin=0.35 * inch,
    )
    title_style = ParagraphStyle(
        'ConsumableReportTitle',
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=14,
        spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        'ConsumableReportMeta',
        fontName='Helvetica',
        fontSize=7,
        leading=9,
        textColor=colors.grey,
        spaceAfter=6,
    )
    cell_style = ParagraphStyle(
        'ConsumableReportCell',
        fontName='Helvetica',
        fontSize=5.5,
        leading=6.5,
    )
    header_style = ParagraphStyle(
        'ConsumableReportHeader',
        parent=cell_style,
        fontName='Helvetica-Bold',
        textColor=colors.black,
    )
    data = [[Paragraph(escape(str(header)), header_style) for header in headers]]
    for values in rows:
        data.append([Paragraph(escape(str(value)), cell_style) for value in values])
    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#d9e7f5')),
                ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#9aa7b5')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 2),
                ('RIGHTPADDING', (0, 0), (-1, -1), 2),
                ('TOPPADDING', (0, 0), (-1, -1), 1.5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
            ]
        )
    )
    document.build(
        [
            Paragraph(title, title_style),
            Paragraph(meta, meta_style),
            table,
        ]
    )
    response.write(buffer.getvalue())
    return response


def report_filename(prefix='assets-report', extension='csv'):
    return f'{prefix}-{timezone.localdate().isoformat()}.{extension}'


def report_filter_options(user):
    employees, locations = selectors.filter_employees_and_locations(user)
    return {
        'categories': AssetCategory.objects.filter(is_active=True).order_by('name'),
        'warehouses': Warehouse.objects.filter(is_active=True).order_by('name'),
        'employees': employees,
        'locations': locations,
        'status_choices': Asset._meta.get_field('status').choices,
    }


def _format_datetime(value):
    if not value:
        return '-'
    return timezone.localtime(value).strftime('%Y-%m-%d %H:%M')


def write_asset_technical_pdf(response, user, asset):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

    detail = selectors.computer_detail_for_asset(asset)
    versions = list(selectors.asset_versions(asset, limit=20))
    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.55 * inch,
        rightMargin=0.55 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
    )
    title_style = ParagraphStyle(
        'TechnicalTitle',
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=17,
        spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        'TechnicalMeta',
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.grey,
        spaceAfter=8,
    )
    section_style = ParagraphStyle(
        'TechnicalSection',
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=12,
        spaceBefore=8,
        spaceAfter=4,
    )
    cell_style = ParagraphStyle(
        'TechnicalCell',
        fontName='Helvetica',
        fontSize=8,
        leading=10,
    )
    label_style = ParagraphStyle(
        'TechnicalLabel',
        parent=cell_style,
        fontName='Helvetica-Bold',
    )
    header_style = ParagraphStyle(
        'TechnicalHeader',
        parent=cell_style,
        fontName='Helvetica-Bold',
        textColor=colors.black,
    )

    def info_table(rows):
        data = [
            [
                Paragraph(escape(str(label)), label_style),
                Paragraph(escape(str(value if value not in (None, '') else '-')), cell_style),
            ]
            for label, value in rows
        ]
        table = Table(data, colWidths=(1.5 * inch, 5.4 * inch))
        table.setStyle(
            TableStyle(
                [
                    ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#9aa7b5')),
                    ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#eef4fa')),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('LEFTPADDING', (0, 0), (-1, -1), 4),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                    ('TOPPADDING', (0, 0), (-1, -1), 3),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                ]
            )
        )
        return table

    story = [
        Paragraph('Technical Sheet', title_style),
        Paragraph(
            f'{escape(asset.name)} - {escape(asset.category.name)} - '
            f'Generated {timezone.localtime().strftime("%Y-%m-%d %H:%M")}',
            meta_style,
        ),
        Paragraph('Asset', section_style),
        info_table(
            [
                ('Inventory number', asset.inventory_number),
                ('Serial number', asset.serial_number),
                ('Name', asset.name),
                ('Category', asset.category.name),
                ('Status', asset.get_status_display()),
                ('Warehouse', asset.current_warehouse.name if asset.current_warehouse else ''),
                ('Brand / Model', f'{asset.brand or "-"} / {asset.model or "-"}'),
                ('Created', _format_datetime(asset.created_at)),
                ('Updated', _format_datetime(asset.updated_at)),
            ]
        ),
        Paragraph('Technical data', section_style),
    ]

    if detail:
        story.append(
            info_table(
                [
                    ('Source', detail.get_capture_source_display()),
                    ('Last update', _format_datetime(detail.updated_at)),
                    ('Updated by', detail.updated_by.username if detail.updated_by else '-'),
                    ('Hostname', detail.hostname),
                    ('Device type', detail.get_device_type_display() if detail.device_type else ''),
                    ('OS', detail.os_name),
                    ('OS version', detail.os_version),
                    ('Architecture', detail.architecture),
                    ('Processor', detail.processor),
                    ('Cores / Threads', f'{detail.cores or "-"} / {detail.threads or "-"}'),
                    ('RAM', f'{detail.ram_total_mb} MB' if detail.ram_total_mb else '-'),
                    ('Disks', json.dumps(detail.disks or [], ensure_ascii=False)),
                    ('GPU', detail.gpu),
                    ('MAC addresses', json.dumps(detail.mac_addresses or [], ensure_ascii=False)),
                    ('Detected serial', detail.detected_serial_number),
                    ('Capture date', _format_datetime(detail.captured_at)),
                    ('Agent version', detail.agent_version),
                ]
            )
        )
        story.append(Paragraph('Peripherals', section_style))
        perifericos = [item for item in (detail.peripherals or []) if isinstance(item, dict)]
        if perifericos:
            filas = [
                [
                    Paragraph('Type', header_style),
                    Paragraph('Name', header_style),
                    Paragraph('Manufacturer', header_style),
                    Paragraph('Serial', header_style),
                ]
            ]
            for item in perifericos:
                filas.append(
                    [
                        Paragraph(escape(str(item.get(campo) or '-')), cell_style)
                        for campo in ('kind', 'name', 'manufacturer', 'serial_number')
                    ]
                )
            tabla_perifericos = Table(
                filas,
                colWidths=(1.0 * inch, 2.6 * inch, 1.7 * inch, 1.6 * inch),
                repeatRows=1,
            )
            tabla_perifericos.setStyle(
                TableStyle(
                    [
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#d9e7f5')),
                        ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#9aa7b5')),
                        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                        ('LEFTPADDING', (0, 0), (-1, -1), 3),
                        ('RIGHTPADDING', (0, 0), (-1, -1), 3),
                        ('TOPPADDING', (0, 0), (-1, -1), 2),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                    ]
                )
            )
            story.append(tabla_perifericos)
        else:
            story.append(Paragraph('No peripherals detected.', cell_style))
    else:
        story.append(Paragraph('No technical data captured yet.', cell_style))

    story.append(Paragraph('Version history', section_style))
    if versions:
        version_data = [
            [
                Paragraph('Version', header_style),
                Paragraph('Date', header_style),
                Paragraph('User', header_style),
                Paragraph('Source', header_style),
                Paragraph('Changed fields', header_style),
            ]
        ]
        puede_ver_software = permissions.can_view_software(user, asset)
        for version in versions:
            changed = json.dumps(
                selectors.visible_changed_fields(version.changed_fields, puede_ver_software),
                ensure_ascii=False,
            )
            version_data.append(
                [
                    Paragraph(str(version.version_number), cell_style),
                    Paragraph(_format_datetime(version.created_at), cell_style),
                    Paragraph(
                        escape(version.created_by.username) if version.created_by else '-',
                        cell_style,
                    ),
                    Paragraph(escape(version.get_source_display()), cell_style),
                    Paragraph(escape(changed[:500]), cell_style),
                ]
            )
        version_table = Table(
            version_data,
            colWidths=(0.6 * inch, 1.0 * inch, 1.0 * inch, 0.7 * inch, 3.6 * inch),
            repeatRows=1,
        )
        version_table.setStyle(
            TableStyle(
                [
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#d9e7f5')),
                    ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#9aa7b5')),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('LEFTPADDING', (0, 0), (-1, -1), 3),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 3),
                    ('TOPPADDING', (0, 0), (-1, -1), 2),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                ]
            )
        )
        story.append(version_table)
    else:
        story.append(Paragraph('No versions recorded yet.', cell_style))

    document.build(story)
    response.write(buffer.getvalue())
    return response
