from datetime import timedelta

from django.contrib.auth.models import User
from django.db import models
from django.db.models import Q

from workOrder.models import Employee, Locations, subcontractor, vendor, workOrder


ASSET_CATEGORY_KIND_CHOICES = (
    ('computer', 'Computer'),
    ('tablet', 'Tablet'),
    ('peripheral', 'Peripheral'),
    ('furniture', 'Furniture'),
    ('uniform', 'Uniform'),
    ('vehicle', 'Vehicle'),
    ('other', 'Other'),
)

WAREHOUSE_TYPE_CHOICES = (
    ('central', 'Central'),
    ('secondary', 'Secondary'),
    ('discontinued', 'Discontinued'),
)

ASSET_STATUS_CHOICES = (
    ('available', 'Available'),
    ('assigned', 'Assigned'),
    ('discontinued', 'Discontinued'),
    ('retired', 'Retired'),
    ('maintenance', 'Maintenance'),
)

MOVEMENT_TYPE_CHOICES = (
    ('entry', 'Entry'),
    ('exit', 'Exit'),
    ('transfer', 'Transfer'),
    ('discontinuation', 'Discontinuation'),
    ('retirement', 'Retirement'),
    ('return', 'Return'),
)

CONSUMABLE_OWNERSHIP_CHOICES = (
    ('company', 'Company'),
    ('third_party', 'Third party'),
)

CONSUMABLE_MOVEMENT_TYPE_CHOICES = (
    ('receipt', 'Receipt'),
    ('consumption', 'Consumption'),
    ('return', 'Return'),
    ('adjustment', 'Adjustment'),
)

CONSUMABLE_MOVEMENT_DIRECTION_CHOICES = (
    ('increase', 'Increase'),
    ('decrease', 'Decrease'),
)

CAPTURE_SOURCE_CHOICES = (
    ('manual', 'Manual'),
    ('agent', 'Agent'),
    ('import', 'Import'),
    ('self_scan', 'Self scan'),
)

ASSET_VERSION_SOURCE_CHOICES = (
    ('manual', 'Manual'),
    ('agent', 'Agent'),
    ('upgrade', 'Upgrade'),
    ('import', 'Import'),
    ('self_scan', 'Self scan'),
)

AUDIT_ENTITY_TYPE_CHOICES = (
    ('asset', 'Asset'),
    ('assignment', 'Assignment'),
    ('warehouse', 'Warehouse'),
    ('uniform', 'Uniform'),
    ('provider', 'Provider'),
    ('consumable', 'Consumable'),
    ('cost', 'Cost'),
    ('capture_device', 'Capture device'),
    ('capture_ticket', 'Capture ticket'),
    ('transfer', 'Transfer'),
    ('inventory_code_settings', 'Inventory code settings'),
)

AUDIT_ACTION_CHOICES = (
    ('create', 'Create'),
    ('update', 'Update'),
    ('assign', 'Assign'),
    ('unassign', 'Unassign'),
    ('return', 'Return'),
    ('replacement', 'Replacement'),
    ('discontinue', 'Discontinue'),
    ('retire', 'Retire'),
    ('cost_change', 'Cost change'),
    ('agent_capture', 'Agent capture'),
    ('revoke_token', 'Revoke token'),
    ('denied', 'Denied'),
    ('issue_scan_ticket', 'Issue scan ticket'),
    ('self_capture', 'Self capture'),
    ('cancel_scan_ticket', 'Cancel scan ticket'),
    ('transfer', 'Transfer'),
    ('scan_alert', 'Scan alert'),
    ('dispute_transfer', 'Dispute transfer'),
    ('resolve_transfer', 'Resolve transfer'),
    ('assign_inventory_code', 'Assign inventory code'),
    ('review_scan_alert', 'Review scan alert'),
)

COMPUTER_TECHNICAL_FIELDS = (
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
SELF_SCAN_KINDS = ('computer', 'tablet')

CAPTURE_TICKET_RESULT_CHOICES = (
    ('pending', 'Pending'),
    ('captured', 'Captured'),
    ('rejected', 'Rejected'),
    ('expired', 'Expired'),
    ('superseded', 'Superseded'),
    ('cancelled', 'Cancelled'),
    ('awaiting_confirmation', 'Awaiting confirmation'),
)

CAPTURE_TICKET_PURPOSE_CHOICES = (
    ('self_scan', 'Self scan'),
    ('register', 'Register'),
)

COMPUTER_DEVICE_TYPE_CHOICES = (
    ('laptop', 'Laptop'),
    ('desktop', 'Desktop'),
    ('all_in_one', 'All in one'),
    ('tablet', 'Tablet'),
    ('mini_pc', 'Mini PC'),
    ('other', 'Other'),
)

ASSET_TRANSFER_STATUS_CHOICES = (
    ('completed', 'Completed'),
    ('disputed', 'Disputed'),
    ('confirmed', 'Confirmed'),
    ('reverted', 'Reverted'),
    ('closed', 'Closed'),
)

TRANSFER_DISPUTE_DAYS = 7

SCAN_ALERT_CHOICES = (
    ('retired', 'Retired'),
    ('discontinued', 'Discontinued'),
    ('maintenance', 'Maintenance'),
    ('inactive', 'Inactive'),
)


class AssetCategory(models.Model):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=150)
    kind = models.CharField(max_length=20, choices=ASSET_CATEGORY_KIND_CHOICES)
    description = models.TextField(blank=True, null=True)
    requires_serial = models.BooleanField(default=True)
    requires_inventory_number = models.BooleanField(default=True)
    requires_technical_sheet = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('name',)

    def __str__(self):
        return self.name


class Warehouse(models.Model):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=150)
    warehouse_type = models.CharField(max_length=20, choices=WAREHOUSE_TYPE_CHOICES)
    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='children',
    )
    is_central = models.BooleanField(default=False)
    address = models.CharField(max_length=250, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('is_central',),
                condition=Q(is_central=True, is_active=True),
                name='uniq_active_central_warehouse',
            ),
        ]

    def __str__(self):
        return self.name


class Asset(models.Model):
    category = models.ForeignKey(AssetCategory, on_delete=models.PROTECT)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    brand = models.CharField(max_length=120, blank=True, null=True)
    model = models.CharField(max_length=120, blank=True, null=True)
    serial_number = models.CharField(max_length=120, blank=True, default='')
    inventory_number = models.CharField(max_length=80, blank=True, default='')
    status = models.CharField(
        max_length=20,
        choices=ASSET_STATUS_CHOICES,
        default='available',
    )
    current_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT)
    is_active = models.BooleanField(default=True)
    needs_review = models.BooleanField(default=False)
    scan_alert = models.CharField(max_length=20, choices=SCAN_ALERT_CHOICES, blank=True, default='')
    acquisition_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )
    purchase_date = models.DateField(blank=True, null=True)
    supplier = models.CharField(max_length=200, blank=True, null=True)
    replacement_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )
    cost_updated_at = models.DateTimeField(blank=True, null=True)
    cost_updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )

    class Meta:
        indexes = [
            models.Index(fields=('category',)),
            models.Index(fields=('status',)),
            models.Index(fields=('current_warehouse',)),
            models.Index(fields=('status', 'current_warehouse')),
            models.Index(fields=('brand',)),
            models.Index(fields=('model',)),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=('serial_number',),
                condition=~Q(serial_number=''),
                name='uniq_asset_serial_number',
            ),
            models.UniqueConstraint(
                fields=('inventory_number',),
                condition=~Q(inventory_number=''),
                name='uniq_asset_inventory_number',
            ),
            models.CheckConstraint(
                check=Q(acquisition_cost__gte=0) | Q(acquisition_cost__isnull=True),
                name='asset_acquisition_cost_non_negative',
            ),
            models.CheckConstraint(
                check=Q(replacement_cost__gte=0) | Q(replacement_cost__isnull=True),
                name='asset_replacement_cost_non_negative',
            ),
        ]

    def __str__(self):
        return self.name


class AssetPhoto(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='photos')
    image = models.ImageField(upload_to='assets/photos/')
    caption = models.CharField(max_length=200, blank=True, null=True)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('asset',),
                condition=Q(is_primary=True),
                name='uniq_primary_photo_per_asset',
            ),
        ]

    def __str__(self):
        return f'{self.asset} photo'


class ComputerAssetDetail(models.Model):
    asset = models.OneToOneField(
        Asset,
        on_delete=models.CASCADE,
        related_name='computer_detail',
    )
    os_name = models.CharField(max_length=100, blank=True, null=True)
    os_version = models.CharField(max_length=100, blank=True, null=True)
    architecture = models.CharField(max_length=50, blank=True, null=True)
    hostname = models.CharField(max_length=150, blank=True, null=True)
    processor = models.CharField(max_length=200, blank=True, null=True)
    cores = models.PositiveIntegerField(blank=True, null=True)
    threads = models.PositiveIntegerField(blank=True, null=True)
    ram_total_mb = models.PositiveIntegerField(blank=True, null=True)
    disks = models.JSONField(default=list, blank=True)
    gpu = models.CharField(max_length=200, blank=True, null=True)
    mac_addresses = models.JSONField(default=list, blank=True)
    device_type = models.CharField(
        max_length=20,
        choices=COMPUTER_DEVICE_TYPE_CHOICES,
        blank=True,
        null=True,
    )
    peripherals = models.JSONField(default=list, blank=True)
    detected_serial_number = models.CharField(max_length=120, blank=True, null=True)
    agent_version = models.CharField(max_length=50, blank=True, null=True)
    capture_source = models.CharField(
        max_length=20,
        choices=CAPTURE_SOURCE_CHOICES,
        default='manual',
    )
    captured_at = models.DateTimeField(blank=True, null=True)
    received_at = models.DateTimeField(blank=True, null=True)
    raw_payload = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )

    def __str__(self):
        return f'{self.asset} technical detail'

    def disk_labels(self):
        etiquetas = []
        for disco in self.disks or []:
            if isinstance(disco, dict):
                modelo = str(disco.get('model') or '').strip() or 'Disk'
                tamano = disco.get('size_gb')
                etiquetas.append(f'{modelo} ({tamano} GB)' if tamano not in (None, '') else modelo)
            elif str(disco).strip():
                etiquetas.append(str(disco).strip())
        return etiquetas

    def mac_addresses_text(self):
        return ', '.join(str(mac).strip() for mac in self.mac_addresses or [] if str(mac).strip())


class ComputerSoftware(models.Model):
    asset = models.ForeignKey(
        Asset,
        on_delete=models.CASCADE,
        related_name='software_items',
    )
    name = models.CharField(max_length=255)
    version = models.CharField(max_length=100, blank=True, null=True)
    publisher = models.CharField(max_length=255, blank=True, null=True)
    install_date = models.DateField(blank=True, null=True)
    capture_source = models.CharField(max_length=20, choices=CAPTURE_SOURCE_CHOICES)
    captured_at = models.DateTimeField()

    class Meta:
        ordering = ('name', 'version', 'id')
        indexes = [
            models.Index(fields=('asset', 'name')),
            models.Index(fields=('name',)),
        ]

    def __str__(self):
        return f'{self.name} {self.version}' if self.version else self.name


class VehicleDetail(models.Model):
    asset = models.OneToOneField(
        Asset,
        on_delete=models.CASCADE,
        related_name='vehicle_detail',
    )
    license_plate = models.CharField(max_length=20, unique=True)
    vin = models.CharField(max_length=50, unique=True)
    year = models.PositiveSmallIntegerField(blank=True, null=True)
    color = models.CharField(max_length=50, blank=True, null=True)
    vehicle_type = models.CharField(max_length=80, blank=True, null=True)
    mileage = models.PositiveIntegerField(default=0)
    soat_number = models.CharField(max_length=80, blank=True, null=True)
    soat_expiry = models.DateField(blank=True, null=True)
    technomechanical_number = models.CharField(max_length=80, blank=True, null=True)
    technomechanical_expiry = models.DateField(blank=True, null=True)
    insurance_number = models.CharField(max_length=80, blank=True, null=True)
    insurance_expiry = models.DateField(blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )

    class Meta:
        indexes = [
            models.Index(fields=('soat_expiry',)),
            models.Index(fields=('technomechanical_expiry',)),
            models.Index(fields=('insurance_expiry',)),
        ]

    def __str__(self):
        return self.license_plate


class UniformDetail(models.Model):
    asset = models.OneToOneField(
        Asset,
        on_delete=models.CASCADE,
        related_name='uniform_detail',
    )
    uniform_code = models.CharField(max_length=80, unique=True)
    garment_type = models.CharField(max_length=120)
    size = models.CharField(max_length=30)
    color = models.CharField(max_length=50, blank=True, null=True)
    lot_code = models.CharField(max_length=80)
    replaces_uniform = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='replacement_units',
    )
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.uniform_code


class AssetVersion(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='versions')
    version_number = models.PositiveIntegerField()
    snapshot = models.JSONField(default=dict)
    changed_fields = models.JSONField(default=dict, blank=True)
    source = models.CharField(
        max_length=20,
        choices=ASSET_VERSION_SOURCE_CHOICES,
        default='manual',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('asset', 'version_number'),
                name='uniq_asset_version_number',
            ),
        ]
        indexes = [
            models.Index(fields=('asset', 'created_at')),
        ]

    def __str__(self):
        return f'{self.asset} v{self.version_number}'


class AssetAssignment(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name='assignments')
    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name='asset_assignments',
    )
    location = models.ForeignKey(
        Locations,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='asset_assignments',
    )
    assigned_at = models.DateTimeField()
    assigned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    observations = models.TextField(blank=True, null=True)
    returned_at = models.DateTimeField(blank=True, null=True)
    returned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    return_reason = models.CharField(max_length=250, blank=True, null=True)
    final_status = models.CharField(
        max_length=20,
        choices=ASSET_STATUS_CHOICES,
        blank=True,
        null=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('asset',),
                condition=Q(returned_at__isnull=True),
                name='uniq_active_assignment_per_asset',
            ),
        ]
        indexes = [
            models.Index(fields=('employee',)),
            models.Index(fields=('location',)),
            models.Index(fields=('returned_at',)),
        ]

    def __str__(self):
        return f'{self.asset} -> {self.employee}'


class WarehouseMovement(models.Model):
    asset = models.ForeignKey(
        Asset,
        on_delete=models.PROTECT,
        related_name='warehouse_movements',
    )
    from_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='movements_from',
    )
    to_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='movements_to',
    )
    movement_type = models.CharField(max_length=30, choices=MOVEMENT_TYPE_CHOICES)
    reason = models.CharField(max_length=250)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )

    class Meta:
        indexes = [
            models.Index(fields=('asset', 'created_at')),
            models.Index(fields=('movement_type',)),
        ]

    def __str__(self):
        return f'{self.asset} {self.movement_type}'


class Provider(models.Model):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    tax_id = models.CharField(max_length=50, blank=True, null=True)
    vendor = models.ForeignKey(
        vendor,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='asset_providers',
    )
    subcontractor = models.ForeignKey(
        subcontractor,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='asset_providers',
    )
    contact_name = models.CharField(max_length=150, blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class ConsumableMaterial(models.Model):
    code = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    unit_of_measure = models.CharField(max_length=30)
    ownership = models.CharField(
        max_length=20,
        choices=CONSUMABLE_OWNERSHIP_CHOICES,
        default='company',
    )
    minimum_stock = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=Q(minimum_stock__gte=0),
                name='consumable_material_minimum_stock_non_negative',
            ),
        ]

    def __str__(self):
        return self.name


class ConsumableLot(models.Model):
    material = models.ForeignKey(
        ConsumableMaterial,
        on_delete=models.PROTECT,
        related_name='lots',
    )
    lot_code = models.CharField(max_length=80)
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name='consumable_lots',
    )
    provider = models.ForeignKey(
        Provider,
        on_delete=models.PROTECT,
        related_name='lots',
    )
    project = models.ForeignKey(
        workOrder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='consumable_lots',
    )
    quantity_received = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    quantity_on_hand = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    unit_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )
    received_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('material', 'lot_code', 'warehouse', 'provider'),
                name='uniq_consumable_lot_per_provider',
            ),
            models.CheckConstraint(
                check=Q(quantity_received__gte=0),
                name='consumable_lot_received_non_negative',
            ),
            models.CheckConstraint(
                check=Q(quantity_on_hand__gte=0),
                name='consumable_lot_on_hand_non_negative',
            ),
        ]

    def __str__(self):
        return f'{self.material} - {self.lot_code}'


class ConsumableMovement(models.Model):
    material = models.ForeignKey(
        ConsumableMaterial,
        on_delete=models.PROTECT,
        related_name='movements',
    )
    lot = models.ForeignKey(
        ConsumableLot,
        on_delete=models.PROTECT,
        related_name='movements',
    )
    movement_type = models.CharField(
        max_length=20,
        choices=CONSUMABLE_MOVEMENT_TYPE_CHOICES,
    )
    direction = models.CharField(
        max_length=10,
        choices=CONSUMABLE_MOVEMENT_DIRECTION_CHOICES,
        blank=True,
        null=True,
    )
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    movement_date = models.DateField()
    employee = models.ForeignKey(
        Employee,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='consumable_movements',
    )
    project = models.ForeignKey(
        workOrder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='consumable_movements',
    )
    provider = models.ForeignKey(
        Provider,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='movements',
    )
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=Q(quantity__gt=0),
                name='consumable_movement_quantity_positive',
            ),
        ]
        indexes = [
            models.Index(fields=('lot', 'movement_date')),
            models.Index(fields=('movement_type',)),
        ]

    def __str__(self):
        return f'{self.material} {self.movement_type} {self.quantity}'


class CaptureDevice(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='asset_capture_devices',
    )
    device_name = models.CharField(max_length=150)
    device_identifier = models.CharField(max_length=150, unique=True)
    token_hash = models.CharField(max_length=128, unique=True)
    is_active = models.BooleanField(default=True)
    last_seen_at = models.DateTimeField(blank=True, null=True)
    revoked_at = models.DateTimeField(blank=True, null=True)
    expires_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )

    def __str__(self):
        return f'{self.device_name} ({self.user})'

    def is_expired(self, now):
        return self.expires_at is not None and self.expires_at <= now


class CaptureTicket(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='asset_capture_tickets',
    )
    purpose = models.CharField(
        max_length=20,
        choices=CAPTURE_TICKET_PURPOSE_CHOICES,
        default='self_scan',
    )
    asset = models.ForeignKey(
        Asset,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='capture_tickets',
    )
    assignment = models.ForeignKey(
        AssetAssignment,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='capture_tickets',
    )
    pending_payload = models.JSONField(default=dict, blank=True)
    token_hash = models.CharField(max_length=128, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(blank=True, null=True)
    result = models.CharField(
        max_length=30,
        choices=CAPTURE_TICKET_RESULT_CHOICES,
        default='pending',
    )
    result_code = models.CharField(max_length=40, blank=True, null=True)
    result_detail = models.CharField(max_length=300, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_ip = models.GenericIPAddressField(blank=True, null=True)

    class Meta:
        indexes = [
            models.Index(fields=('user', 'created_at')),
        ]
        constraints = [
            models.CheckConstraint(
                check=~Q(purpose='self_scan') | Q(asset__isnull=False, assignment__isnull=False),
                name='self_scan_ticket_has_asset_and_assignment',
            ),
        ]

    def is_usable(self, now):
        return self.result == 'pending' and self.used_at is None and self.expires_at > now

    def is_awaiting_confirmation(self, now):
        return self.result == 'awaiting_confirmation' and self.expires_at > now

    def __str__(self):
        objetivo = self.asset or self.get_purpose_display()
        return f'Ticket {self.pk} {objetivo} ({self.result})'


class AssetTransfer(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name='transfers')
    from_assignment = models.ForeignKey(
        AssetAssignment,
        on_delete=models.PROTECT,
        related_name='transfers_out',
    )
    to_assignment = models.ForeignKey(
        AssetAssignment,
        on_delete=models.PROTECT,
        related_name='transfers_in',
    )
    ticket = models.ForeignKey(
        CaptureTicket,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transfers',
    )
    transferred_at = models.DateTimeField()
    status = models.CharField(
        max_length=20,
        choices=ASSET_TRANSFER_STATUS_CHOICES,
        default='completed',
    )
    disputed_at = models.DateTimeField(blank=True, null=True)
    disputed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    dispute_reason = models.CharField(max_length=500, blank=True, null=True)
    resolved_at = models.DateTimeField(blank=True, null=True)
    resolved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    resolution_note = models.CharField(max_length=500, blank=True, null=True)

    class Meta:
        ordering = ('-transferred_at', '-id')
        indexes = [
            models.Index(fields=('status',)),
            models.Index(fields=('transferred_at',)),
        ]

    def dispute_deadline(self):
        return self.transferred_at + timedelta(days=TRANSFER_DISPUTE_DAYS)

    def changed_hands(self):
        return self.to_assignment.returned_at is not None

    def can_be_disputed(self, now):
        return self.status == 'completed' and now < self.dispute_deadline() and not self.changed_hands()

    def __str__(self):
        return f'{self.asset} transfer ({self.status})'


class InventoryCodeSettings(models.Model):
    enabled = models.BooleanField(default=False)
    prefix = models.CharField(max_length=20, blank=True, default='')
    number_length = models.PositiveSmallIntegerField(default=5)
    next_number = models.PositiveIntegerField(default=1)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )

    class Meta:
        constraints = [
            models.CheckConstraint(check=Q(number_length__gte=1), name='inventory_code_length_gte_1'),
            models.CheckConstraint(check=Q(next_number__gte=1), name='inventory_code_next_gte_1'),
        ]

    @classmethod
    def load(cls):
        configuracion, _ = cls.objects.get_or_create(pk=1)
        return configuracion

    def format_code(self, number):
        return f'{self.prefix}{number:0{self.number_length}d}'

    def __str__(self):
        return 'Inventory code settings'


class AssetAuditLog(models.Model):
    entity_type = models.CharField(max_length=30, choices=AUDIT_ENTITY_TYPE_CHOICES)
    entity_id = models.CharField(max_length=64)
    action = models.CharField(max_length=40, choices=AUDIT_ACTION_CHOICES)
    before = models.JSONField(default=dict, blank=True)
    after = models.JSONField(default=dict, blank=True)
    reason = models.CharField(max_length=250, blank=True, null=True)
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    capture_device = models.ForeignKey(
        CaptureDevice,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
    )
    capture_ticket = models.ForeignKey(
        CaptureTicket,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.CharField(max_length=300, blank=True, null=True)

    class Meta:
        indexes = [
            models.Index(fields=('entity_type', 'entity_id')),
            models.Index(fields=('created_at',)),
            models.Index(fields=('user',)),
        ]

    def __str__(self):
        return f'{self.entity_type} {self.entity_id} {self.action}'
