from django.db import models
from decimal import Decimal

class Supplier(models.Model):
    name = models.CharField(max_length=200, unique=True)
    contact_person = models.CharField(max_length=200, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    phone = models.CharField(max_length=50, null=True, blank=True)

    def __str__(self):
        return self.name

class Inventory(models.Model):
    class Unit(models.TextChoices):
        KILOGRAM = 'KG', 'kg'
        GRAM = 'G', 'g'
        LITRE = 'L', 'Litre'
        MILLILITRE = 'ML', 'ml'
        UNIT = 'UNIT', 'Unit'

    name = models.CharField(max_length=200)
    amount_in_stock = models.DecimalField(max_digits=10, decimal_places=3, default=0)
    minimum_stock_level = models.DecimalField(max_digits=10, decimal_places=3, default=0, help_text="Alert if stock falls below this")
    unit = models.CharField(max_length=10, choices=Unit.choices)
    cost_per_unit = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.name} ({self.amount_in_stock} {self.get_unit_display()})"
    
    def is_low_stock(self):
        return self.amount_in_stock < self.minimum_stock_level

    class Meta:
        verbose_name_plural = "Inventories"

class PurchaseOrder(models.Model):
    class Status(models.TextChoices):
        ORDERED = 'ORDERED', 'Ordered'
        SHIPPED = 'SHIPPED', 'Shipped'
        RECEIVED = 'RECEIVED', 'Received'

    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True)
    date_ordered = models.DateField()
    date_received = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ORDERED)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_status = self.status

    @property
    def total_cost(self):
        return sum(item.get_line_total() for item in self.items.all())

    # ---  PROPERTIES FOR FINANCIALS ---
    @property
    def amount_paid(self):
        """Sums all linked Expenses (Invoices)."""
        # Checks if the related_name='expenses' exists on the Invoice model
        if hasattr(self, 'expenses'):
            return sum(expense.amount for expense in self.expenses.all())
        return Decimal(0)

    @property
    def balance_due(self):
        """Total Cost - Amount Paid"""
        return self.total_cost - self.amount_paid

    def save(self, *args, **kwargs):
        # LOGIC: If status changes to RECEIVED, add items to stock
        if self.status == self.Status.RECEIVED and self._original_status != self.Status.RECEIVED:
            # Loop through all items in this PO and add to inventory
            for item in self.items.all():
                if item.inventory_item:
                    # Logic assumes units match (e.g., bought 1000g, adding 1000g)
                    item.inventory_item.amount_in_stock += item.quantity_ordered
                    item.inventory_item.save()
        
        super().save(*args, **kwargs)
        self._original_status = self.status

    def __str__(self):
        return f"PO #{self.id} - {self.get_status_display()}"

class PurchaseOrderItem(models.Model):
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name='items')
    inventory_item = models.ForeignKey(Inventory, on_delete=models.SET_NULL, null=True)
    quantity_ordered = models.DecimalField(max_digits=10, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)

    def get_line_total(self):
        return self.quantity_ordered * self.unit_cost

    def __str__(self):
        return f"Item for PO #{self.purchase_order.id}"
    