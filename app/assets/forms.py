from django import forms
from django.db import models
from django.utils import timezone

from workOrder.models import Employee, Locations

from assets.models import Asset, AssetCategory, AssetPhoto, ComputerAssetDetail, Warehouse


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


class CaptureDeviceForm(AssetFormMixin, forms.Form):
    employee = forms.ModelChoiceField(queryset=Employee.objects.none())
    device_name = forms.CharField(max_length=150)
    device_identifier = forms.CharField(max_length=150)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['employee'].queryset = Employee.objects.filter(
            is_active=True,
            user__isnull=False,
            user__is_active=True,
        ).select_related('user').order_by('first_name', 'last_name')
        self.style_fields()
