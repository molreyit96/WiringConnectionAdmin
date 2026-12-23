from decimal import Decimal

from django import forms
from django.db import models
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.html import format_html

from workOrder.models import Employee, Locations, workOrder

from assets.selectors import employees_for_location
from assets.models import (
    Asset,
    AssetCategory,
    AssetPhoto,
    ComputerAssetDetail,
    ConsumableMaterial,
    InventoryCodeSettings,
    Provider,
    UniformDetail,
    VehicleDetail,
    Warehouse,
)


def work_order_label(order):
    location = order.Location.name if order.Location_id else 'No location'
    return f'{order.workOrderId} · {order.prismID or "—"} · {location}'


class WorkOrderSearchSelect(forms.Select):
    def __init__(self, search_url='', attrs=None):
        super().__init__(attrs)
        self.search_url = search_url

    def optgroups(self, name, value, attrs=None):
        selected = [item for item in value if item]
        options = [self.create_option(name, '', '---------', not selected, 0)]
        if selected:
            order = workOrder.objects.select_related('Location').filter(pk__in=selected).first()
            if order:
                options.append(self.create_option(name, str(order.pk), work_order_label(order), True, 1))
        return [(None, options, 0)]

    def render(self, name, value, attrs=None, renderer=None):
        select_id = (attrs or {}).get('id') or self.attrs.get('id') or f'id_{name}'
        search = format_html(
            '<input type="search" class="form-control assets-search-input mb-2" id="{0}_search" autocomplete="off" '
            'placeholder="Type at least 2 characters of the work order, PRISM ID or PO" '
            'aria-label="Search work orders" aria-controls="{0}" data-work-order-search="{1}">'
            '<p class="form-text mt-0 mb-1" id="{0}_status" aria-live="polite"></p>',
            select_id,
            self.search_url,
        )
        return search + super().render(name, value, attrs, renderer)


class AssetFormMixin:
    def style_fields(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault('class', 'form-select')
            else:
                widget.attrs.setdefault('class', 'form-control')


class AssetCategoryForm(AssetFormMixin, forms.ModelForm):
    class Meta:
        model = AssetCategory
        fields = (
            'code',
            'name',
            'kind',
            'description',
            'requires_serial',
            'requires_inventory_number',
            'requires_technical_sheet',
            'is_active',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()


class WarehouseForm(AssetFormMixin, forms.ModelForm):
    class Meta:
        model = Warehouse
        fields = (
            'code',
            'name',
            'warehouse_type',
            'parent',
            'is_central',
            'address',
            'is_active',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        parent_queryset = Warehouse.objects.filter(is_active=True)
        if self.instance.pk:
            parent_queryset = parent_queryset.exclude(pk=self.instance.pk)
        self.fields['parent'].queryset = parent_queryset.order_by('name')
        self.style_fields()

    def clean(self):
        cleaned = super().clean()
        parent = cleaned.get('parent')
        if parent and self.instance.pk and parent.pk == self.instance.pk:
            self.add_error('parent', 'A warehouse cannot be its own parent.')
        return cleaned


class AssetForm(AssetFormMixin, forms.ModelForm):
    class Meta:
        model = Asset
        fields = (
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
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'purchase_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, can_manage_cost=False, **kwargs):
        super().__init__(*args, **kwargs)
        category_queryset = AssetCategory.objects.filter(is_active=True)
        if self.instance.pk and self.instance.category_id:
            category_queryset = AssetCategory.objects.filter(
                models.Q(is_active=True) | models.Q(pk=self.instance.category_id),
            )
        self.fields['category'].queryset = category_queryset.order_by('name')
        if self.instance.pk:
            warehouse_queryset = Warehouse.objects.filter(is_active=True)
            if self.instance.current_warehouse_id:
                warehouse_queryset = Warehouse.objects.filter(
                    models.Q(is_active=True) | models.Q(pk=self.instance.current_warehouse_id),
                )
        else:
            warehouse_queryset = Warehouse.objects.filter(is_active=True, is_central=True)
        self.fields['current_warehouse'].queryset = warehouse_queryset.order_by('name')
        if not self.instance.pk:
            central = Warehouse.objects.filter(is_central=True, is_active=True).first()
            if central:
                self.fields['current_warehouse'].initial = central
        if not can_manage_cost:
            for field in ('acquisition_cost', 'purchase_date', 'supplier', 'replacement_cost'):
                self.fields.pop(field, None)
        self.style_fields()

    def clean(self):
        cleaned = super().clean()
        category = cleaned.get('category')
        warehouse = cleaned.get('current_warehouse')
        serial_number = (cleaned.get('serial_number') or '').strip()
        inventory_number = (cleaned.get('inventory_number') or '').strip()
        if category:
            if category.requires_serial and not serial_number:
                self.add_error('serial_number', 'Serial number is required for this category.')
            if category.requires_inventory_number and not inventory_number:
                self.add_error('inventory_number', 'Inventory number is required for this category.')
        if warehouse and not warehouse.is_active:
            self.add_error('current_warehouse', 'Select an active warehouse.')
        if not self.instance.pk and warehouse and not warehouse.is_central:
            self.add_error('current_warehouse', 'New assets must be placed in the central warehouse.')
        return cleaned


class AssetPhotoForm(AssetFormMixin, forms.ModelForm):
    class Meta:
        model = AssetPhoto
        fields = ('image', 'caption', 'is_primary')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()


class AssignmentForm(AssetFormMixin, forms.Form):
    employee = forms.ModelChoiceField(queryset=Employee.objects.none())
    location = forms.ModelChoiceField(queryset=Locations.objects.none())
    assigned_at = forms.DateTimeField(
        widget=forms.DateTimeInput(
            attrs={'type': 'datetime-local'},
            format='%Y-%m-%dT%H:%M',
        ),
        input_formats=('%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'),
    )
    observations = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 3}),
    )

    def __init__(self, *args, manager_location=None, **kwargs):
        super().__init__(*args, **kwargs)
        if manager_location:
            self.fields['employee'].queryset = employees_for_location(manager_location)
        else:
            self.fields['employee'].queryset = Employee.objects.filter(is_active=True).order_by(
                'first_name',
                'last_name',
            )
        location_queryset = Locations.objects.filter(is_active=True).order_by('name')
        if manager_location:
            location_queryset = location_queryset.filter(pk=manager_location.pk)
        self.fields['location'].queryset = location_queryset
        if manager_location:
            self.fields['location'].initial = manager_location
        self.fields['assigned_at'].initial = timezone.localtime().strftime('%Y-%m-%dT%H:%M')
        self.style_fields()


class ReassignForm(AssignmentForm):
    reason = forms.CharField(max_length=250, widget=forms.Textarea(attrs={'rows': 2}))


class ReturnForm(AssetFormMixin, forms.Form):
    reason = forms.CharField(max_length=250, widget=forms.Textarea(attrs={'rows': 2}))
    returned_at = forms.DateTimeField(
        widget=forms.DateTimeInput(
            attrs={'type': 'datetime-local'},
            format='%Y-%m-%dT%H:%M',
        ),
        input_formats=('%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'),
    )
    final_status = forms.ChoiceField(
        choices=(
            ('available', 'Available'),
            ('maintenance', 'Maintenance'),
            ('discontinued', 'Discontinued'),
            ('retired', 'Retired'),
        ),
    )
    destination_warehouse = forms.ModelChoiceField(
        queryset=Warehouse.objects.none(),
        required=False,
    )

    def __init__(self, *args, asset=None, can_discontinue=False, **kwargs):
        super().__init__(*args, **kwargs)
        warehouses = Warehouse.objects.filter(is_active=True).order_by('name')
        self.fields['destination_warehouse'].queryset = warehouses
        if asset:
            self.fields['destination_warehouse'].initial = asset.current_warehouse
        if not can_discontinue:
            self.fields['final_status'].choices = (
                ('available', 'Available'),
                ('maintenance', 'Maintenance'),
            )
        self.fields['returned_at'].initial = timezone.localtime().strftime('%Y-%m-%dT%H:%M')
        self.style_fields()


class WarehouseMovementForm(AssetFormMixin, forms.Form):
    to_warehouse = forms.ModelChoiceField(queryset=Warehouse.objects.none())
    movement_type = forms.ChoiceField(
        choices=(
            ('transfer', 'Transfer'),
            ('return', 'Return'),
            ('discontinuation', 'Discontinuation'),
            ('retirement', 'Retirement'),
        ),
    )
    reason = forms.CharField(max_length=250, widget=forms.Textarea(attrs={'rows': 2}))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))

    def __init__(self, *args, asset=None, **kwargs):
        super().__init__(*args, **kwargs)
        warehouses = Warehouse.objects.filter(is_active=True).order_by('name')
        if asset:
            warehouses = warehouses.exclude(pk=asset.current_warehouse_id)
        self.fields['to_warehouse'].queryset = warehouses
        self.style_fields()


class DiscontinueForm(WarehouseMovementForm):
    final_status = forms.ChoiceField(
        choices=(
            ('discontinued', 'Discontinued'),
            ('retired', 'Retired'),
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop('movement_type', None)
        self.fields['to_warehouse'].queryset = self.fields['to_warehouse'].queryset.filter(
            warehouse_type='discontinued',
        )


class ComputerAssetDetailForm(AssetFormMixin, forms.ModelForm):
    class Meta:
        model = ComputerAssetDetail
        fields = (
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
        )
        widgets = {
            'disks': forms.Textarea(attrs={'rows': 3}),
            'mac_addresses': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['disks'].help_text = 'JSON list of disk objects.'
        self.fields['mac_addresses'].help_text = 'JSON list of MAC addresses.'
        self.style_fields()


CAPTURE_EXPIRY_CHOICES = (('7', '7 days'), ('30', '30 days'), ('90', '90 days'), ('never', 'Never'))


def expiry_days(value):
    return None if value == 'never' else int(value)


class InventoryCodeSettingsForm(AssetFormMixin, forms.ModelForm):
    class Meta:
        model = InventoryCodeSettings
        fields = ('enabled', 'prefix', 'number_length', 'next_number')
        labels = {
            'enabled': 'Generate inventory numbers automatically',
            'number_length': 'Number length',
            'next_number': 'Next number',
        }
        help_texts = {
            'prefix': 'Optional, for example WC-.',
            'number_length': 'Digits of the consecutive number, padded with zeros.',
            'next_number': 'The next generated code uses this number.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['number_length'].widget.attrs.update({'min': 1, 'max': 12})
        self.fields['next_number'].widget.attrs['min'] = 1
        self.style_fields()


class PendingLocationForm(AssetFormMixin, forms.Form):
    location = forms.ModelChoiceField(
        queryset=Locations.objects.filter(is_active=True).order_by('name'),
        empty_label='Choose a location',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()


class CaptureDeviceRenewForm(forms.Form):
    expires_in = forms.ChoiceField(choices=CAPTURE_EXPIRY_CHOICES, initial='30')


class CaptureDeviceForm(AssetFormMixin, forms.Form):
    employee = forms.ModelChoiceField(queryset=Employee.objects.none())
    device_name = forms.CharField(max_length=150)
    device_identifier = forms.CharField(max_length=150)
    expires_in = forms.ChoiceField(
        label='Token expires in',
        choices=CAPTURE_EXPIRY_CHOICES,
        initial='30',
        required=False,
    )

    def clean_expires_in(self):
        return self.cleaned_data.get('expires_in') or '30'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['employee'].queryset = Employee.objects.filter(
            is_active=True,
            user__isnull=False,
            user__is_active=True,
        ).select_related('user').order_by('first_name', 'last_name')
        self.style_fields()


class UniformUnitForm(AssetFormMixin, forms.Form):
    category = forms.ModelChoiceField(queryset=AssetCategory.objects.none())
    current_warehouse = forms.ModelChoiceField(queryset=Warehouse.objects.none())
    name = forms.CharField(required=False, max_length=200)
    description = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))
    brand = forms.CharField(required=False, max_length=120)
    model = forms.CharField(required=False, max_length=120)
    serial_number = forms.CharField(required=False, max_length=120)
    inventory_number = forms.CharField(required=False, max_length=80)
    acquisition_cost = forms.DecimalField(required=False, min_value=0, max_digits=12, decimal_places=2)
    purchase_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    supplier = forms.CharField(required=False, max_length=200)
    replacement_cost = forms.DecimalField(required=False, min_value=0, max_digits=12, decimal_places=2)
    uniform_code = forms.CharField(max_length=80)
    garment_type = forms.CharField(max_length=120)
    size = forms.CharField(max_length=30)
    color = forms.CharField(required=False, max_length=50)
    lot_code = forms.CharField(max_length=80)
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))

    def __init__(self, *args, can_manage_cost=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = AssetCategory.objects.filter(
            is_active=True,
            kind='uniform',
        ).order_by('name')
        warehouses = Warehouse.objects.filter(is_active=True, is_central=True).order_by('name')
        self.fields['current_warehouse'].queryset = warehouses
        central = warehouses.first()
        if central:
            self.fields['current_warehouse'].initial = central
        if not can_manage_cost:
            for field in ('acquisition_cost', 'purchase_date', 'supplier', 'replacement_cost'):
                self.fields.pop(field, None)
        self.style_fields()


class VehicleForm(AssetFormMixin, forms.Form):
    license_plate = forms.CharField(max_length=20)
    vin = forms.CharField(max_length=50)
    year = forms.IntegerField(required=False, min_value=0, max_value=32767)
    color = forms.CharField(required=False, max_length=50)
    vehicle_type = forms.CharField(required=False, max_length=80)
    mileage = forms.IntegerField(required=False, min_value=0)
    soat_number = forms.CharField(required=False, max_length=80)
    soat_expiry = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    technomechanical_number = forms.CharField(required=False, max_length=80)
    technomechanical_expiry = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
    insurance_number = forms.CharField(required=False, max_length=80)
    insurance_expiry = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()


class VehicleCreateForm(VehicleForm):
    category = forms.ModelChoiceField(queryset=AssetCategory.objects.none())
    current_warehouse = forms.ModelChoiceField(queryset=Warehouse.objects.none())
    name = forms.CharField(required=False, max_length=200)
    description = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))
    brand = forms.CharField(required=False, max_length=120)
    model = forms.CharField(required=False, max_length=120)
    serial_number = forms.CharField(required=False, max_length=120)
    inventory_number = forms.CharField(required=False, max_length=80)
    acquisition_cost = forms.DecimalField(required=False, min_value=0, max_digits=12, decimal_places=2)
    purchase_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    supplier = forms.CharField(required=False, max_length=200)
    replacement_cost = forms.DecimalField(required=False, min_value=0, max_digits=12, decimal_places=2)

    def __init__(self, *args, can_manage_cost=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = AssetCategory.objects.filter(
            is_active=True,
            kind='vehicle',
        ).order_by('name')
        warehouses = Warehouse.objects.filter(is_active=True, is_central=True).order_by('name')
        self.fields['current_warehouse'].queryset = warehouses
        central = warehouses.first()
        if central:
            self.fields['current_warehouse'].initial = central
        if not can_manage_cost:
            for field in ('acquisition_cost', 'purchase_date', 'supplier', 'replacement_cost'):
                self.fields.pop(field, None)
        self.style_fields()


class UniformReplacementForm(AssetFormMixin, forms.Form):
    new_uniform = forms.ModelChoiceField(queryset=Asset.objects.none())
    reason = forms.CharField(max_length=250, widget=forms.Textarea(attrs={'rows': 2}))
    observations = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 3}),
    )

    def __init__(self, *args, assignment=None, **kwargs):
        super().__init__(*args, **kwargs)
        queryset = Asset.objects.filter(
            is_active=True,
            status='available',
            category__kind='uniform',
            uniform_detail__isnull=False,
        ).select_related('category', 'current_warehouse')
        if assignment:
            queryset = queryset.exclude(pk=assignment.asset_id)
        self.fields['new_uniform'].queryset = queryset.order_by('name')
        self.style_fields()


class VehicleAssignForm(AssignmentForm):
    initial_mileage = forms.IntegerField(min_value=0)

    def __init__(self, *args, asset=None, **kwargs):
        super().__init__(*args, **kwargs)
        if asset and hasattr(asset, 'vehicle_detail'):
            self.fields['initial_mileage'].initial = asset.vehicle_detail.mileage
        self.style_fields()


class VehicleReturnForm(ReturnForm):
    final_mileage = forms.IntegerField(min_value=0)

    def __init__(self, *args, asset=None, **kwargs):
        super().__init__(*args, asset=asset, **kwargs)
        if asset and hasattr(asset, 'vehicle_detail'):
            self.fields['final_mileage'].initial = asset.vehicle_detail.mileage
        self.style_fields()


class ProviderForm(AssetFormMixin, forms.ModelForm):
    class Meta:
        model = Provider
        fields = (
            'code',
            'name',
            'tax_id',
            'vendor',
            'subcontractor',
            'contact_name',
            'phone',
            'email',
            'is_active',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()


class ConsumableMaterialForm(AssetFormMixin, forms.ModelForm):
    class Meta:
        model = ConsumableMaterial
        fields = (
            'code',
            'name',
            'description',
            'unit_of_measure',
            'ownership',
            'minimum_stock',
            'is_active',
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()


class ConsumableReceiptForm(AssetFormMixin, forms.Form):
    material = forms.ModelChoiceField(queryset=ConsumableMaterial.objects.none())
    provider = forms.ModelChoiceField(queryset=Provider.objects.none())
    warehouse = forms.ModelChoiceField(queryset=Warehouse.objects.none())
    project = forms.ModelChoiceField(
        queryset=workOrder.objects.none(),
        required=False,
        label='Project / work order',
        widget=WorkOrderSearchSelect(search_url=reverse_lazy('assets:consumable_project_search')),
    )
    lot_code = forms.CharField(max_length=80)
    quantity = forms.DecimalField(min_value=Decimal('0.01'), max_digits=12, decimal_places=2)
    unit_cost = forms.DecimalField(
        required=False,
        min_value=Decimal('0'),
        max_digits=12,
        decimal_places=2,
    )
    received_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))

    def __init__(self, *args, can_manage_cost=False, manager_location=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['material'].queryset = ConsumableMaterial.objects.filter(
            is_active=True,
        ).order_by('name')
        self.fields['provider'].queryset = Provider.objects.filter(
            is_active=True,
        ).order_by('name')
        self.fields['warehouse'].queryset = Warehouse.objects.filter(
            is_active=True,
        ).exclude(warehouse_type='discontinued').order_by('name')
        projects = workOrder.objects.all()
        if manager_location:
            projects = projects.filter(Location=manager_location)
            self.fields['project'].required = True
        self.fields['project'].queryset = projects
        self.fields['received_date'].initial = timezone.localdate()
        if not can_manage_cost:
            self.fields.pop('unit_cost', None)
        self.style_fields()


class ConsumableConsumptionForm(AssetFormMixin, forms.Form):
    project = forms.ModelChoiceField(
        queryset=workOrder.objects.none(),
        label='Project / work order',
    )
    employee = forms.ModelChoiceField(queryset=Employee.objects.none(), label='Responsible employee')
    quantity = forms.DecimalField(min_value=Decimal('0.01'), max_digits=12, decimal_places=2)
    movement_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))

    def __init__(self, *args, lot=None, manager_location=None, **kwargs):
        super().__init__(*args, **kwargs)
        projects = workOrder.objects.select_related('Location').order_by('workOrderId', 'id')
        if lot and lot.project_id:
            projects = projects.filter(pk=lot.project_id)
        elif manager_location:
            projects = projects.filter(Location=manager_location)
        self.fields['project'].queryset = projects
        if lot and lot.project_id:
            self.fields['project'].initial = lot.project_id
        if manager_location:
            self.fields['employee'].queryset = employees_for_location(manager_location)
        else:
            self.fields['employee'].queryset = Employee.objects.filter(
                is_active=True,
            ).order_by('first_name', 'last_name')
        self.fields['movement_date'].initial = timezone.localdate()
        self.style_fields()


class ConsumableReturnForm(AssetFormMixin, forms.Form):
    project = forms.ModelChoiceField(
        queryset=workOrder.objects.none(),
        required=False,
        label='Project / work order',
    )
    employee = forms.ModelChoiceField(
        queryset=Employee.objects.none(),
        required=False,
        label='Employee returning',
    )
    quantity = forms.DecimalField(min_value=Decimal('0.01'), max_digits=12, decimal_places=2)
    movement_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))

    def __init__(self, *args, lot=None, manager_location=None, **kwargs):
        super().__init__(*args, **kwargs)
        projects = workOrder.objects.select_related('Location').order_by('workOrderId', 'id')
        if lot and lot.project_id:
            projects = projects.filter(pk=lot.project_id)
        elif manager_location:
            projects = projects.filter(Location=manager_location)
        self.fields['project'].queryset = projects
        if lot and lot.project_id:
            self.fields['project'].initial = lot.project_id
        if manager_location:
            self.fields['employee'].queryset = employees_for_location(manager_location)
        else:
            self.fields['employee'].queryset = Employee.objects.filter(
                is_active=True,
            ).order_by('first_name', 'last_name')
        self.fields['movement_date'].initial = timezone.localdate()
        self.style_fields()


class ConsumableAdjustmentForm(AssetFormMixin, forms.Form):
    direction = forms.ChoiceField(
        choices=(
            ('increase', 'Increase'),
            ('decrease', 'Decrease'),
        ),
    )
    quantity = forms.DecimalField(min_value=Decimal('0.01'), max_digits=12, decimal_places=2)
    reason = forms.CharField(max_length=250, widget=forms.Textarea(attrs={'rows': 2}))
    movement_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['movement_date'].initial = timezone.localdate()
        self.style_fields()
