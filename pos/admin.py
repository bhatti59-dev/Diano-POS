from django.contrib import admin
from django import forms
from .models import PurchasePayment
from .models import (
    Category, Product, Customer, Supplier,
    InventoryLog, StockAdjustment, Slide, Payment,
    Expense, SaleOrder, SaleOrderItem, SaleOrderReturn,
    PurchaseOrder, PurchaseItem,
)



# -------------------------
# Category Admin (flat)
# -------------------------
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


# -------------------------
# Product Form (simple)
# -------------------------
class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = "__all__"


# -------------------------
# Product Admin
# -------------------------
class ProductAdmin(admin.ModelAdmin):
    form = ProductForm
    list_display = ("name", "category", "cost_price", "unit_price", "stock", "sku")
    list_filter = ("category",)
    search_fields = ("name", "sku")


# -------------------------
# Customer Admin
# -------------------------
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "balance")
    search_fields = ("name", "phone")


# -------------------------
# Supplier Admin
# -------------------------
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("name", "contact_person", "email", "phone")
    search_fields = ("name", "contact_person", "email", "phone")


# -------------------------
# Inventory Log Admin
# -------------------------
class InventoryLogAdmin(admin.ModelAdmin):
    list_display = ("product", "reason", "change", "timestamp")
    list_filter = ("reason", "timestamp")
    search_fields = ("product__name",)


# -------------------------
# Stock Adjustment Admin
# -------------------------
class StockAdjustmentAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "quantity_change", "reason", "created_by", "created_at")
    list_filter = ("created_at",)
    search_fields = ("product__name", "created_by")


# -------------------------
# Slide Admin
# -------------------------
class SlideAdmin(admin.ModelAdmin):
    list_display = ("title", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("title",)


# -------------------------
# Payment Admin
# -------------------------
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "sale_order", "amount", "method", "transaction_id", "date")
    list_filter = ("method", "date")
    search_fields = ("transaction_id", "sale_order__id")


# -------------------------
# Expense Admin
# -------------------------
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "amount", "date")
    list_filter = ("category", "date")
    search_fields = ("title",)


# -------------------------
# SaleOrder Admin
# -------------------------
class SaleOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "sale_date", "grand_total", "amount_paid", "amount_due", "payment_method")
    list_filter = ("payment_method", "sale_date")
    search_fields = ("customer__name",)


class SaleOrderItemAdmin(admin.ModelAdmin):
    list_display = ("order", "product", "quantity", "unit_price")
    list_filter = ("product",)
    search_fields = ("order__id", "product__name")


class SaleOrderReturnAdmin(admin.ModelAdmin):
    list_display = ("order", "item", "quantity", "refund_amount", "created_at")
    list_filter = ("created_at",)
    search_fields = ("order__id", "item__product__name")


# -------------------------
# Purchase (Multi-Item) Admin
# -------------------------
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "supplier", "purchase_date", "grand_total")
    list_filter = ("purchase_date", "supplier")
    search_fields = ("id", "supplier__name")


class PurchaseItemAdmin(admin.ModelAdmin):
    list_display = ("order", "product", "quantity", "unit_price")
    list_filter = ("product", "order__purchase_date")
    search_fields = ("order__id", "product__name")

class PurchasePaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "amount", "method", "transaction_id", "date")
    list_filter = ("method", "date")
    search_fields = ("transaction_id", "order__id")

admin.site.register(PurchasePayment, PurchasePaymentAdmin)

# -------------------------
# Register Models
# -------------------------
admin.site.register(Category, CategoryAdmin)
admin.site.register(Product, ProductAdmin)
admin.site.register(Customer, CustomerAdmin)
admin.site.register(Supplier, SupplierAdmin)

admin.site.register(InventoryLog, InventoryLogAdmin)
admin.site.register(StockAdjustment, StockAdjustmentAdmin)
admin.site.register(Slide, SlideAdmin)
admin.site.register(Payment, PaymentAdmin)
admin.site.register(Expense, ExpenseAdmin)

admin.site.register(SaleOrder, SaleOrderAdmin)
admin.site.register(SaleOrderItem, SaleOrderItemAdmin)
admin.site.register(SaleOrderReturn, SaleOrderReturnAdmin)

admin.site.register(PurchaseOrder, PurchaseOrderAdmin)
admin.site.register(PurchaseItem, PurchaseItemAdmin)
