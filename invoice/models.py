from django.db import models
# Create your models here.
class CustomerInvoice(models.Model):
    """
    An invoice generated for a customer Order.
    """
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        SENT = 'SENT', 'Sent'
        PAID = 'PAID', 'Paid'
        OVERDUE = 'OVERDUE', 'Overdue'

    order = models.ForeignKey("order.Order", on_delete=models.CASCADE, related_name='invoices')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    date_issued = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"Invoice #{self.id} for Order #{self.order.id} (${self.amount}) - {self.get_status_display()}"


class Expense(models.Model):
    """
    A general business expense (e.g., rent, utilities).
    """
    class Type(models.TextChoices):
        UTILITIES = 'UTILITIES', 'Utilities'
        RENT = 'RENT', 'Rent'
        SOFTWARE = 'SOFTWARE', 'Software'
        INVENTORY_PURCHASE = 'INVENTORY_PURCHASE', 'Inventory Purchase'
        OTHER = 'OTHER', 'Other'

    description = models.CharField(max_length=300)
    type = models.CharField(max_length=20, choices=Type.choices)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date_paid = models.DateField(null=True)
    purchase_order = models.ForeignKey(
        'inventory.PurchaseOrder', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='expenses' 
    )
    def __str__(self):
        return f"{self.get_type_display()} Expense: {self.description} (${self.amount})"

    class Meta:
        ordering = ['-date_paid']