
from django.contrib import admin
from .models import CustomerInvoice, Expense

@admin.register(CustomerInvoice)
class CustomerInvoiceAdmin(admin.ModelAdmin):
    list_display = ('id', 'order_link', 'amount', 'status', 'date_issued')
    list_filter = ('status', 'date_issued')

    def order_link(self, obj):
        # Note: This relies on the relationship to the Order model
        return f"Order #{obj.order.id} - {obj.order.customer_name}"
    order_link.short_description = "Order"

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('description', 'type', 'amount', 'date_paid')
    list_filter = ('type', 'date_paid')
    search_fields = ('description',)
    date_hierarchy = 'date_paid'