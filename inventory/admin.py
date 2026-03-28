from django.contrib import admin
from django.utils.html import format_html
from django.db.models import F
from .models import Supplier, Inventory, PurchaseOrder, PurchaseOrderItem
from invoice.models import Expense 

class PurchaseInvoiceInline(admin.TabularInline):
    model = Expense
    extra = 0
    fields = ('type', 'amount', 'date_paid', 'description')
    
    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        # 1. Force type to INVENTORY
        formset.form.base_fields['type'].initial = 'INVENTORY'
        
        # 2. Auto-fill Description if the PO (obj) exists
        if obj:
             supplier_name = obj.supplier.name if obj.supplier else "Unknown"
             formset.form.base_fields['description'].initial = f"Payment for PO #{obj.id} - {supplier_name}"
             
        return formset
    
class PurchaseOrderItemInline(admin.TabularInline):
    model = PurchaseOrderItem
    extra = 1
    autocomplete_fields = ['inventory_item']

# --- Custom Filter for Low Stock ---
class LowStockFilter(admin.SimpleListFilter):
    title = 'Stock Status'
    parameter_name = 'stock_status'

    def lookups(self, request, model_admin):
        return (
            ('low', 'Low Stock'),
            ('ok', 'OK'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'low':
            return queryset.filter(amount_in_stock__lte=F('minimum_stock_level'))
        if self.value() == 'ok':
            return queryset.filter(amount_in_stock__gt=F('minimum_stock_level'))

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact_person', 'email', 'phone')
    search_fields = ('name', 'contact_person')

@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'amount_in_stock', 'unit', 'minimum_stock_level', 'stock_status')
    search_fields = ('name',)
    list_filter = ('unit', LowStockFilter)
    list_editable = ('amount_in_stock', 'minimum_stock_level')

    def stock_status(self, obj):
        if obj.is_low_stock():
            return format_html('<span style="color: red; font-weight: bold;">⚠️ Low Stock</span>')
        return format_html('<span style="color: green;">OK</span>')
    stock_status.short_description = "Status"

@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'supplier', 'date_ordered', 'status', 'total_cost_display', 'amount_paid_display', 'balance_due_display')
    list_filter = ('status', 'date_ordered')
    inlines = [PurchaseOrderItemInline , PurchaseInvoiceInline]
    date_hierarchy = 'date_ordered'
    
    # Organized Fieldsets
    fieldsets = (
        ('Order Info', {
            'fields': ('supplier', 'status', 'date_ordered', 'date_received')
        }),
        ('Financials', {
            'fields': ('total_cost_display', 'amount_paid_display', 'balance_due_display')
        }),
    )

    readonly_fields = ('total_cost_display', 'amount_paid_display', 'balance_due_display')

    # --- Display Functions ---

    def total_cost_display(self, obj):
        return f"${obj.total_cost:.2f}"
    total_cost_display.short_description = "Total Cost"

    def amount_paid_display(self, obj):
        return f"${obj.amount_paid:.2f}"
    amount_paid_display.short_description = "Amount Paid"

    def balance_due_display(self, obj):
        balance = obj.balance_due
        # Red if we owe money (>0), Green if fully paid (<=0)
        color = "red" if balance > 0 else "green"
        formatted_balance = f"${balance:.2f}"
        return format_html('<span style="color: {}; font-weight: bold;">{}</span>', color, formatted_balance)
    balance_due_display.short_description = "Balance Due"

    # --- Logic Hook ---
    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)