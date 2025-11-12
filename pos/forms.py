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
from .models import SaleOrder, Payment, Customer  # Payment optional but useful for choices

class SaleOrderForm(ModelForm):
    """
    - previous_balance_display: visible field users edit
    - previous_balance: actual model field (hidden in form; we set it from the display value)
    - pay_amount/pay_method/pay_txn: optional create-time payment inputs (form-only)
    """

    # What user sees/edits
    previous_balance_display = forms.DecimalField(
        required=False,
        min_value=Decimal("0.00"),
        widget=NumberInput(attrs={
            "class": "form-control",
            "step": "0.01",
            "id": "id_previous_balance_display"
        }),
        label="Previous Balance",
        help_text="Auto-fetched from customer; you can edit it."
    )

    # Hidden: the real model field value we will save
    previous_balance = forms.DecimalField(
        required=False,
        min_value=Decimal("0.00"),
        widget=forms.HiddenInput(),
        label="(hidden) Previous Balance"
    )

    # Optional payment-on-create
    pay_amount = forms.DecimalField(
        required=False,
        min_value=Decimal("0.00"),
        widget=NumberInput(attrs={"class": "form-control", "step": "0.01", "id": "id_pay_amount"}),
        label="Payment Amount"
    )
    # choices for payment row (not order-level) — use Payment.Method if present, else fallback
    pay_method = forms.ChoiceField(
        required=False,
        choices=(getattr(getattr(Payment, "Method", None), "choices", None) or
                 (("CASH","Cash"), ("CARD","Card"), ("BANK","Bank Transfer"), ("OTHER","Other"), ("CREDIT","Credit"))),
        widget=Select(attrs={"class": "form-select", "id": "id_pay_method"}),
        label="Payment Method"
    )
    pay_txn = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control"}),
        label="Transaction ID"
    )

    # Your model has sale_date (DateTimeField); we’ll render a date input.
    sale_date = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
        label="Sale Date/Time"
    )

    class Meta:
        model = SaleOrder
        # ONLY real model fields go here
        fields = [
            "customer",
            "sale_date",
            "discount_amount",
            "payment_method",
            "note",
            "previous_balance",   # the real model field (we’ll set it from *_display)
        ]
        widgets = {
            "customer": Select(attrs={"class": "form-select", "id": "id_customer"}),
            "discount_amount": NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0",
                                                  "id": "id_discount_amount"}),
            "payment_method": Select(attrs={"class": "form-select"}),
            "note": Textarea(attrs={"class": "form-control", "rows": 2}),
            # previous_balance is hidden above; we don’t render it directly
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # If user already typed prev balance in the UI, don't override
        display_has_value = self.is_bound and str(self.data.get("previous_balance_display", "")).strip() != ""
        hidden_has_value  = self.is_bound and str(self.data.get("previous_balance", "")).strip() != ""

        # Determine customer id (bound form or instance)
        cust_id = self.data.get("customer") if self.is_bound else getattr(self.instance, "customer_id", None)

        # Prefill from customer.balance if nothing typed yet
        if not display_has_value and not hidden_has_value and cust_id:
            try:
                customer = Customer.objects.get(pk=cust_id)
                bal = customer.balance or Decimal("0.00")
                self.initial.setdefault("previous_balance_display", bal)
                self.initial.setdefault("previous_balance", bal)
            except Customer.DoesNotExist:
                pass

        # Prefill sale_date if instance already has it
        if not self.is_bound and getattr(self.instance, "sale_date", None):
            # For datetime-local, convert to value attr format if needed; Django handles it fine as a datetime
            self.initial.setdefault("sale_date", self.instance.sale_date)

    def clean(self):
        cleaned = super().clean()

        # previous_balance: copy from display field
        prev_display = cleaned.get("previous_balance_display")
        prev_hidden  = cleaned.get("previous_balance")
        prev = (prev_display if prev_display is not None
                else (prev_hidden if prev_hidden is not None else Decimal("0.00")))
        if prev < 0:
            self.add_error("previous_balance_display", "Balance amount cannot be negative.")

        disc = cleaned.get("discount_amount") or Decimal("0.00")
        if disc < 0:
            self.add_error("discount_amount", "Discount cannot be negative.")

        pay = cleaned.get("pay_amount") or Decimal("0.00")
        if pay < 0:
            self.add_error("pay_amount", "Payment cannot be negative.")

        # Enforce CREDIT at order level
        credit_value = getattr(SaleOrder.PaymentMethod, "CREDIT", "CREDIT")
        order_method = cleaned.get("payment_method")
        if order_method == credit_value:
            pay = Decimal("0.00")
            cleaned["pay_method"] = ""  # not required if pay=0 and method=CREDIT

        # If paying > 0, a payment method is required
        if pay > 0 and not cleaned.get("pay_method"):
            self.add_error("pay_method", "Select a payment method.")

        # write normalized values back
        cleaned["previous_balance"] = prev
        cleaned["discount_amount"] = disc
        cleaned["pay_amount"] = pay
        return cleaned

class SaleOrderItemForm(ModelForm):
    class Meta:
        model = SaleOrderItem
        fields = ["product", "quantity", "unit_price", "discount"]
        widgets = {
            "product": Select(attrs={"class": "form-select"}),
            "quantity": NumberInput(attrs={"class": "form-control", "step": "1", "min": "0"}),
            "unit_price": NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
            "discount": NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
        }

SaleOrderItemFormSet = inlineformset_factory(
    SaleOrder,
    SaleOrderItem,
    form=SaleOrderItemForm,
    extra=1,
    can_delete=True
)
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
# forms.py
from django import forms
from django.forms import ModelForm, NumberInput, TextInput, Select
from .models import Product

class QuickProductForm(ModelForm):
    class Meta:
        model = Product
        # Use the actual field names on Product
        fields = ["category", "name", "unit_price"]
        widgets = {
            "category": Select(attrs={"class": "form-select"}),
            "name": TextInput(attrs={"class": "form-control", "placeholder": "e.g., Blue T-Shirt (M)"}),
            "unit_price": NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0", "id": "id_unit_price"}),
        }
