from django.contrib import admin
from django.utils.html import format_html
from .models import Employee, Order, PrintJob, ExtraDecoration
from invoice.models import CustomerInvoice 

# --- Inlines ---

class PrintJobInline(admin.TabularInline):
    model = PrintJob
    extra = 0
    fields = (
        'printer', 
        'material_used', 
        'material_amount_used',
        'designer', 
        'designer_cost', 
        'colourer', 
        'colourer_cost', 
        'status', 
        'start_time', 
        'end_time', 
        'total_cost_display'
    )
    readonly_fields = ('total_cost_display',)

    def total_cost_display(self, obj):
        # Uses the @property total_cost from PrintJob model
        return f"${obj.total_cost:.2f}"
    total_cost_display.short_description = "Job Total"
2
class ExtraDecorationsInline(admin.TabularInline):
    """New Inline for the ExtraDecorations model"""
    model = ExtraDecoration
    extra = 0
    fields = (
        'material_used', 
        'material_amount_used', 
        'status', 
        'start_time', 
        'end_time', 
        'total_cost_display'
    )
    readonly_fields = ('total_cost_display',)

    def total_cost_display(self, obj):
        return f"${obj.total_cost:.2f}"
    total_cost_display.short_description = "Cost"

class CustomerInvoiceInline(admin.TabularInline):
    model = CustomerInvoice
    extra = 0
    fields = ('amount', 'status', 'date_issued')
    readonly_fields = ('date_issued',) 

# --- Admin Views ---

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    # Removed pay_rate from list_display as it was deleted from model
    list_display = ('name', 'role', 'age')
    list_filter = ('role',)
    search_fields = ('name',)

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer_name', 'status', 'total_cost_display', 'selling_price', 'balance_due_display', 'profit_display')
    list_filter = ('status', 'date_due')
    search_fields = ('customer_name', 'description', 'id')
    date_hierarchy = 'date_created'
    
    # Added ExtraDecorationsInline to the list
    inlines = [PrintJobInline, ExtraDecorationsInline, CustomerInvoiceInline]

    fieldsets = (
        ('Customer Info', {
            'fields': ('customer_name', 'customer_contact', 'description')
        }),
        ('Status & Dates', {
            'fields': ('status', 'date_due', 'date_created')
        }),
        ('Financials (Costs)', {
            # Removed designer_cost/colourer_cost as they are no longer fields on Order.
            # Only 'other_costs' is manually editable on the main order now.
            'fields': ('other_costs',) 
        }),
        ('Sales & Payments', {
            'fields': ('selling_price', 'amount_paid_display', 'balance_due_display'),
        }),
        ('Profit Calculation', {
            'fields': ('material_cost_display', 'total_cost_display', 'profit_display'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('date_created', 'material_cost_display', 'total_cost_display', 'profit_display', 'amount_paid_display', 'balance_due_display')

    def material_cost_display(self, obj):
        return f"${obj.material_cost:.2f}"
    material_cost_display.short_description = "Material Cost"

    def total_cost_display(self, obj):
        return f"${obj.total_cost:.2f}"
    total_cost_display.short_description = "Total Cost"

    def amount_paid_display(self, obj):
        return f"${obj.amount_paid:.2f}"
    amount_paid_display.short_description = "Total Paid (Invoices)"

    def balance_due_display(self, obj):
        balance = obj.balance_due
        color = "red" if balance > 0 else "green"
        formatted_balance = f"${balance:.2f}"
        return format_html('<span style="color: {}; font-weight: bold;">{}</span>', color, formatted_balance)
    balance_due_display.short_description = "Balance Due"

    def profit_display(self, obj):
        profit = obj.profit
        color = "green" if profit >= 0 else "red"
        formatted_profit = f"${profit:.2f}"
        return format_html('<span style="color: {}; font-weight: bold;">{}</span>', color, formatted_profit)
    profit_display.short_description = "Profit"