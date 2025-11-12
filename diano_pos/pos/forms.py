from decimal import Decimal
from .models import PurchaseOrder, PurchaseItem, PurchasePayment
from decimal import Decimal
from .models import Payment

from django import forms
from django.forms import (
    ModelForm, NumberInput, Textarea, Select,
    inlineformset_factory, BaseInlineFormSet
)

from .models import (
    Category, Product, Customer, Supplier,
    Payment, Expense,
    SaleOrder, SaleOrderItem, SaleOrderReturn,
    PurchaseOrder, PurchaseItem,
)


# -------------------------
# Categories (flat)
# -------------------------
class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
        }


# -------------------------
# Product (simple — flat category)
# -------------------------
class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "category",
            "name",
            "cost_price",
            "unit_price",
            "stock",
            "reorder_level",
        ]
        widgets = {
            "category": Select(attrs={"class": "form-select"}),
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "cost_price": NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
            "unit_price": NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
            "stock": NumberInput(attrs={"class": "form-control", "step": "1", "min": "0"}),
            "reorder_level": NumberInput(attrs={"class": "form-control", "step": "1", "min": "0"}),
        }


# Optional quick form (kept simple; safe if referenced anywhere)
class ProductSaleQuickForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["category", "name", "unit_price"]
        widgets = {
            "category": Select(attrs={"class": "form-select"}),
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "unit_price": NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
        }

    def save(self, commit=True):
        obj = super().save(commit=False)
        # sensible defaults if your model allows nulls
        if obj.cost_price is None:
            obj.cost_price = obj.unit_price or Decimal("0.00")
        if obj.stock is None:
            obj.stock = 0
        if obj.reorder_level is None:
            obj.reorder_level = 0
        if commit:
            obj.save()
        return obj


# -------------------------
# Customers
# -------------------------
class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ["name", "phone"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
        }


# -------------------------
# Suppliers
# -------------------------
class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ["name", "email", "phone"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
        }


# -------------------------
# Payments
# -------------------------
class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ["amount", "method", "transaction_id", "date"]  # ← added date
        widgets = {
            "amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
            "method": forms.Select(attrs={"class": "form-select"}),
            "transaction_id": forms.TextInput(attrs={"class": "form-control"}),
            "date": forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}),  # ← added
        }



# -------------------------
# Expenses
# -------------------------
class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["title", "category", "amount", "date", "notes"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "category": Select(attrs={"class": "form-select"}),
            "amount": NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "notes": Textarea(attrs={"class": "form-control", "rows": 2}),
        }


# -------------------------
# Sales: Order + Items
# -------------------------
# forms.py
from decimal import Decimal
from django import forms
from django.forms import ModelForm, NumberInput, Textarea, Select
from .models import SaleOrder, Payment

class SaleOrderForm(ModelForm):
    # read-only display on UI for convenience (we won’t save this)
    previous_balance_display = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "readonly": "readonly"}),
        label="Previous Balance"
    )

    # Payment-on-create fields
    pay_amount = forms.DecimalField(
        required=False, min_value=Decimal("0.00"),
        widget=NumberInput(attrs={"class": "form-control", "step": "0.01"}),
        label="Payment Amount"
    )
    pay_method = forms.ChoiceField(
        required=False,
        choices=getattr(Payment, "Method", (("CASH","Cash"),("CREDIT","Credit"),("BANK","Bank Transfer"))),
        widget=Select(attrs={"class": "form-select"}),
        label="Payment Method"
    )
    pay_txn = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control"}),
        label="Transaction ID"
    )

    class Meta:
        model = SaleOrder
        fields = ["customer", "discount_amount", "payment_method", "note"]
        widgets = {
            "customer": Select(attrs={"class": "form-select", "id": "id_customer"}),
            "discount_amount": NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
            "payment_method": Select(attrs={"class": "form-select"}),  # order-level method if you keep it
            "note": Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def clean(self):
        cleaned = super().clean()
        amt = cleaned.get("pay_amount") or Decimal("0.00")
        method = cleaned.get("pay_method")
        if amt > 0 and not method:
            self.add_error("pay_method", "Select a payment method.")
        return cleaned


class SaleOrderItemForm(ModelForm):
    class Meta:
        model = SaleOrderItem
        fields = ["product", "quantity", "unit_price", "discount"]
        widgets = {
            "product": Select(attrs={"class": "form-select"}),
            "quantity": NumberInput(attrs={"class": "form-control", "min": "1", "step": "1"}),
            "unit_price": NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
            "discount": NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
        }

    def clean(self):
        cleaned = super().clean()
        product = cleaned.get("product")
        qty = cleaned.get("quantity") or 0
        price = cleaned.get("unit_price") or Decimal("0.00")
        disc = cleaned.get("discount") or Decimal("0.00")

        if product and price == Decimal("0.00"):
            cleaned["unit_price"] = product.unit_price

        if product and qty > (product.stock or 0):
            raise forms.ValidationError(f"Not enough stock for {product.name} (have {product.stock})")

        if disc > (qty * price):
            raise forms.ValidationError("Discount cannot exceed line total")

        return cleaned


class BaseSaleOrderItemFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        valid_items = 0
        for form in self.forms:
            if form.cleaned_data and not form.cleaned_data.get("DELETE", False):
                product = form.cleaned_data.get("product")
                qty = form.cleaned_data.get("quantity") or 0
                if product and qty > 0:
                    valid_items += 1
        if valid_items == 0:
            raise forms.ValidationError("Add at least one product line.")


SaleOrderItemFormSet = inlineformset_factory(
    SaleOrder,
    SaleOrderItem,
    form=SaleOrderItemForm,
    formset=BaseSaleOrderItemFormSet,
    extra=1,
    can_delete=True,
)


# -------------------------
# Sale Order Returns / Exchange
# -------------------------
class SaleOrderReturnForm(forms.ModelForm):
    class Meta:
        model = SaleOrderReturn
        fields = ["quantity", "refund_amount", "reason"]
        widgets = {
            "quantity": NumberInput(attrs={"class": "form-control", "min": "1"}),
            "refund_amount": NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
            "reason": forms.TextInput(attrs={"class": "form-control"}),
        }


class SaleOrderExchangeForm(forms.Form):
    return_item = forms.IntegerField(widget=forms.HiddenInput())
    return_quantity = forms.IntegerField(min_value=1, widget=NumberInput(attrs={"class": "form-control"}))
    new_product = forms.ModelChoiceField(
        queryset=Product.objects.all(),
        widget=Select(attrs={"class": "form-select"}),
    )
    new_quantity = forms.IntegerField(min_value=1, widget=NumberInput(attrs={"class": "form-control"}))
    reason = forms.CharField(required=False, widget=forms.TextInput(attrs={"class": "form-control"}))


# -------------------------
# Purchases (Multi-Item)
# -------------------------
class PurchaseOrderForm(ModelForm):
    class Meta:
        model = PurchaseOrder
        fields = ["supplier", "discount_amount", "note", "purchase_date"]  # ← added
        widgets = {
            "supplier": Select(attrs={"class": "form-select"}),
            "discount_amount": NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
            "note": Textarea(attrs={"class": "form-control", "rows": 2}),
            "purchase_date": forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}),  # ←
        }


class PurchaseItemForm(ModelForm):
    class Meta:
        model = PurchaseItem
        fields = ["product", "quantity", "unit_price"]
        widgets = {
            "product": Select(attrs={"class": "form-select"}),
            "quantity": NumberInput(attrs={"class": "form-control", "min": "1", "step": "1"}),
            "unit_price": NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
        }

    def clean(self):
        cleaned = super().clean()
        product = cleaned.get("product")
        qty = cleaned.get("quantity") or 0
        price = cleaned.get("unit_price") or Decimal("0.00")

        if product and price == Decimal("0.00"):
            cleaned["unit_price"] = product.cost_price or product.unit_price

        if qty <= 0:
            raise forms.ValidationError("Quantity must be at least 1")

        return cleaned


class BasePurchaseItemFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        count = 0
        for f in self.forms:
            if f.cleaned_data and not f.cleaned_data.get("DELETE", False):
                if f.cleaned_data.get("product") and (f.cleaned_data.get("quantity") or 0) > 0:
                    count += 1
        if count == 0:
            raise forms.ValidationError("Add at least one product line.")


PurchaseItemFormSet = inlineformset_factory(
    PurchaseOrder,
    PurchaseItem,
    form=PurchaseItemForm,
    formset=BasePurchaseItemFormSet,
    extra=1,
    can_delete=True,
)
class PurchasePaymentForm(forms.ModelForm):
    class Meta:
        model = PurchasePayment
        fields = ["amount", "method", "transaction_id", "date"]
        widgets = {
            "amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
            "method": forms.Select(attrs={"class": "form-select"}),
            "transaction_id": forms.TextInput(attrs={"class": "form-control"}),
            "date": forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}),
        }
