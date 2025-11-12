from io import BytesIO
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from django.utils.timezone import now
from datetime import timedelta
from django.shortcuts import render, get_object_or_404
from django.db.models import Sum
from pos.models import SaleOrder, Customer
from decimal import Decimal
from datetime import timedelta
import csv
from openpyxl import Workbook
from django.db.models import Q
from django import forms
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum, F, DecimalField, ExpressionWrapper
from django.db.models.functions import TruncDate
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.utils.dateparse import parse_date
from django.utils.timezone import now
from .models import PurchaseOrder, PurchaseItem, PurchasePayment
from .forms import PurchasePaymentForm
from django.utils.dateparse import parse_date
from django.db.models import Sum
from openpyxl import Workbook
from django.http import HttpResponse
from django.db.models import Q
from django.http import JsonResponse
from django.utils.html import escape
from django.http import JsonResponse, HttpResponseBadRequest
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import get_object_or_404, render, redirect
from django.db import transaction
from decimal import Decimal
from .models import Customer, Product, SaleOrder, SaleOrderItem, Payment, InventoryLog
from .forms import SaleOrderForm, SaleOrderItemFormSet  # ensure these exist
from django.core.exceptions import ValidationError

# ---- import your models and forms (safe: views can import models/forms) ----
from .models import (
    Category, Product, Customer, StockAdjustment, InventoryLog,
    Supplier, Expense, Payment,
    SaleOrder, SaleOrderItem, SaleOrderReturn, 
    PurchaseOrder, PurchaseItem, PurchasePayment,   # ← add this
)

from .forms import (
    CategoryForm, ProductForm, CustomerForm, SupplierForm,
    PaymentForm, ExpenseForm,
    SaleOrderForm, SaleOrderItemFormSet,
    PurchaseOrderForm, PurchaseItemFormSet,
)

# ---------------- Authentication ----------------
def user_login(request):
    if request.method == "POST":
        user = authenticate(
            request,
            username=request.POST.get("username"),
            password=request.POST.get("password"),
        )
        if user:
            login(request, user)
            return redirect("dashboard")
        messages.error(request, "Invalid username or password")
    return render(request, "pos/login.html")


# views.py
def user_logout(request):
    logout(request)
    return redirect("login")
# ---------------- Dashboard ---------------- 
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, F, ExpressionWrapper, DecimalField
from django.db.models.functions import TruncDate
from django.utils.timezone import now
from datetime import timedelta
from pos.models import SaleOrder, PurchaseOrder, PurchaseItem, Product, PurchasePayment, Customer


@login_required
def dashboard(request):
    today = now().date()
    month_start = today.replace(day=1)
    last_30_days = today - timedelta(days=29)

    # --- SALES METRICS ---
    today_sales = (
        SaleOrder.objects.filter(sale_date__date=today)
        .aggregate(total=Sum("grand_total"))["total"] or 0
    )
    month_sales = (
        SaleOrder.objects.filter(sale_date__date__gte=month_start)
        .aggregate(total=Sum("grand_total"))["total"] or 0
    )

    # --- PURCHASE METRICS ---
    purchase_total_expr = ExpressionWrapper(
        F("quantity") * F("unit_price"), output_field=DecimalField()
    )

    today_purchases = (
        PurchaseItem.objects.filter(order__purchase_date__date=today)
        .aggregate(total=Sum(purchase_total_expr))["total"] or 0
    )
    month_purchases = (
        PurchaseItem.objects.filter(order__purchase_date__date__gte=month_start)
        .aggregate(total=Sum(purchase_total_expr))["total"] or 0
    )

    # --- PROFITS ---
    today_profit = today_sales - today_purchases
    month_profit = month_sales - month_purchases

    # --- INVENTORY ---
    total_products = Product.objects.count()
    total_stock_units = Product.objects.aggregate(total=Sum("stock"))["total"] or 0
    low_stock = Product.objects.filter(stock__lte=F("reorder_level")).count()

    # --- SALES TREND (Last 30 Days) ---
    sales_trend_qs = (
        SaleOrder.objects.filter(sale_date__date__gte=last_30_days)
        .annotate(day=TruncDate("sale_date"))
        .values("day")
        .annotate(total=Sum("grand_total"))
        .order_by("day")
    )
    sales_labels = [entry["day"].strftime("%b %d") for entry in sales_trend_qs]
    sales_data = [float(entry["total"]) for entry in sales_trend_qs]

    # --- TOP PRODUCTS ---
    top_products_qs = (
        PurchaseItem.objects.filter(order__purchase_date__date__gte=last_30_days)
        .values("product__name")
        .annotate(total_qty=Sum("quantity"))
        .order_by("-total_qty")[:5]
    )
    top_products_labels = [entry["product__name"] for entry in top_products_qs]
    top_products_data = [int(entry["total_qty"]) for entry in top_products_qs]

    # --- PURCHASE PAYMENTS (This Month) ---
    purchase_payments_month = (
        PurchasePayment.objects.filter(date__date__gte=month_start)
        .aggregate(total=Sum("amount"))["total"] or 0
    )

    # --- PURCHASE PAYMENT TREND ---
    pp_trend_qs = (
        PurchasePayment.objects.filter(date__date__gte=last_30_days)
        .annotate(day=TruncDate("date"))
        .values("day")
        .annotate(total=Sum("amount"))
        .order_by("day")
    )
    pp_trend_labels = [entry["day"].strftime("%b %d") for entry in pp_trend_qs]
    pp_trend_data = [float(entry["total"]) for entry in pp_trend_qs]

    # --- SALES BREAKDOWN ---
    sales_qs = SaleOrder.objects.all()

    # Total Paid, Due, and Grand Totals
    paid_sales = sales_qs.aggregate(total=Sum("amount_paid"))["total"] or 0
    total_sales = sales_qs.aggregate(total=Sum("grand_total"))["total"] or 0

    # ✅ Only include current sale orders that still have some due
    due_sales = sales_qs.filter(amount_due__gt=0).aggregate(total=Sum("amount_due"))["total"] or 0

    # ✅ Total due from all customers (current balance, not duplicate from sales)
    total_due_customers = Customer.objects.filter(balance__gt=0).aggregate(total=Sum("balance"))["total"] or 0
    # --- KPIs for Template Loop ---
    kpis = [
        ("Today’s Sales", today_sales, "primary"),
        ("Month Sales", month_sales, "primary"),
        ("Low Stock Items", low_stock, "danger"),
    ]

    # --- CONTEXT ---
    context = {
        "today": today,
        "today_sales": float(today_sales),
        "month_sales": float(month_sales),
        "today_purchases": float(today_purchases),
        "month_purchases": float(month_purchases),
        "today_profit": float(today_profit),
        "month_profit": float(month_profit),

        "total_products": total_products,
        "total_stock_units": total_stock_units,
        "low_stock": low_stock,

        "sales_labels": sales_labels,
        "sales_data": sales_data,
        "top_products_labels": top_products_labels,
        "top_products_data": top_products_data,
        "purchase_payments_month": float(purchase_payments_month),
        "pp_trend_labels": pp_trend_labels,
        "pp_trend_data": pp_trend_data,

        "paid_sales": float(paid_sales),
        "due_sales": float(due_sales),
        "total_sales": float(total_sales),
        "total_due_customers": float(total_due_customers),

        "kpis": kpis,
    }

    return render(request, "pos/dashboard.html", context)
# ---------------- Inventory ----------------
@login_required
def inventory_dashboard(request):
    q = (request.GET.get("q") or "").strip()
    categories = Category.objects.all().order_by("name")
    products = Product.objects.select_related("category").all().order_by("name")
    if q:
        products = products.filter(
            Q(name__icontains=q) | Q(sku__icontains=q) | Q(category__name__icontains=q)
        )
    low_stock_products = products.filter(stock__lte=F("reorder_level"))
    return render(
        request, "pos/inventory_dashboard.html",
        {"categories": categories, "products": products, "low_stock_products": low_stock_products, "q": q},
    )

@login_required
def stock_adjust_create(request):
    # expose created_at to allow manual date
    StockAdjForm = forms.modelform_factory(
        StockAdjustment,
        fields=("product", "quantity_change", "reason", "created_at"),  # ← include created_at
        widgets={
            "product": forms.Select(attrs={"class": "form-select"}),
            "quantity_change": forms.NumberInput(attrs={"class": "form-control"}),
            "reason": forms.TextInput(attrs={"class": "form-control"}),
            "created_at": forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}),
        },
    )

    if request.method == "POST":
        form = StockAdjForm(request.POST)
        if form.is_valid():
            adj = form.save(commit=False)
            adj.created_by = request.user.username
            adj.save()
            # Log at chosen date
            InventoryLog.objects.create(
                product=adj.product,
                change=adj.quantity_change,
                reason=InventoryLog.Reason.ADJUSTMENT,
                note=adj.reason or "Manual adjustment",
                timestamp=adj.created_at,                      # ← use manual date
            )
            messages.success(request, "Stock adjusted successfully.")
            return redirect("inventory_dashboard")
    else:
        form = StockAdjForm()
    return render(request, "pos/stock_adjust_form.html", {"form": form})
@login_required
def inventory_logs(request):
    q = (request.GET.get("q") or "").strip()
    logs = InventoryLog.objects.select_related("product").order_by("-timestamp")
    if q:
        logs = logs.filter(
            Q(product__name__icontains=q) |
            Q(reason__icontains=q) |
            Q(note__icontains=q)
        )
    return render(request, "pos/inventory_logs.html", {"logs": logs, "q": q})

@login_required
def restock_product(request, pk):
    product = get_object_or_404(Product, pk=pk)

    class RestockForm(forms.Form):
        quantity = forms.IntegerField(min_value=1, label="Quantity to Add",
                                      widget=forms.NumberInput(attrs={"class": "form-control"}))
        date = forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"})  # ← new

    if request.method == "POST":
        form = RestockForm(request.POST)
        if form.is_valid():
            qty = form.cleaned_data["quantity"]
            ts = form.data.get("date") or None
            product.stock = (product.stock or 0) + qty
            product.save(update_fields=["stock"])
            InventoryLog.objects.create(
                product=product,
                change=qty,
                reason=InventoryLog.Reason.PURCHASE,
                note="Manual Restock",
                timestamp=now(),            )
            messages.success(request, f"Restocked {qty} units of {product.name}.")
            return redirect("inventory_dashboard")
    else:
        form = RestockForm()
    return render(request, "pos/restock_form.html", {"form": form, "product": product})

@login_required
def inventory_report(request):
    labels, data = [], []
    for cat in Category.objects.prefetch_related("products"):
        labels.append(cat.name)
        data.append(sum(p.stock for p in cat.products.all()))
    return render(request, "pos/inventory_report.html", {"labels": labels, "data": data, "total_items": sum(data)})

@login_required
def export_inventory_csv(request):
    products = Product.objects.select_related("category")
    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = 'attachment; filename="inventory.csv"'
    writer = csv.writer(resp)
    writer.writerow(["ID", "Name", "SKU", "Category", "Stock", "Unit Price", "Reorder Level"])
    for p in products:
        writer.writerow(
            [
                p.id,
                p.name,
                p.sku,
                p.category.name if p.category else "",
                p.stock,
                float(p.unit_price),
                p.reorder_level,
            ]
        )
    return resp

# ---------------- Categories ----------------
@login_required
def category_list(request):
    return render(request, "pos/category_list.html", {"categories": Category.objects.all().order_by("name")})

@login_required
def category_create(request):
    form = CategoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category created.")
        return redirect("category_list")
    return render(request, "pos/category_form.html", {"form": form})

@login_required
def category_update(request, pk):
    cat = get_object_or_404(Category, pk=pk)
    form = CategoryForm(request.POST or None, instance=cat)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category updated.")
        return redirect("category_list")
    return render(request, "pos/category_form.html", {"form": form, "category": cat})

@login_required
def category_delete(request, pk):
    cat = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        cat.delete()
        messages.success(request, "Category deleted.")
        return redirect("category_list")
    return render(request, "pos/confirm_delete.html", {"object": cat, "type": "Category"})

# ---------------- Products ----------------
@login_required
def product_list(request):
    q = (request.GET.get("q") or "").strip()
    products = Product.objects.select_related("category").order_by("name")
    if q:
        products = products.filter(
            Q(name__icontains=q) |
            Q(sku__icontains=q) |
            Q(category__name__icontains=q)
        )
    return render(request, "pos/product_list.html", {"products": products, "q": q})

@login_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "✅ Product added successfully.")
            return redirect("product_list")
        else:
            messages.error(request, "⚠️ Please correct the errors below.")
    else:
        form = ProductForm()
    return render(request, "pos/product_form.html", {"form": form})

@login_required
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    old_stock = product.stock
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if request.method == "POST" and form.is_valid():
        updated = form.save()
        diff = (updated.stock or 0) - (old_stock or 0)
        if diff != 0:
            reason = InventoryLog.Reason.PURCHASE if diff > 0 else InventoryLog.Reason.ADJUSTMENT
            InventoryLog.objects.create(
                product=updated, change=diff, reason=reason, note="Manual stock update"
            )
        messages.success(request, "Product updated.")
        return redirect("product_list")
    return render(request, "pos/product_form.html", {"form": form, "product": product})

@login_required

def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        # Prevent deleting products referenced by purchase items or inventory logs
        if PurchaseItem.objects.filter(product=product).exists() or product.inventorylog_set.exists():
            messages.error(
                request,
                "Cannot delete this product because it has related purchase items or inventory records.",
            )
            return redirect("product_list")
        product.delete()
        messages.success(request, "Product deleted.")
        return redirect("product_list")
    return render(request, "pos/confirm_delete.html", {"object": product, "type": "Product"})

# ---------------- Suppliers ----------------
@login_required
def supplier_list(request):
    q = (request.GET.get("q") or "").strip()
    suppliers = Supplier.objects.all().order_by("name")
    if q:
        suppliers = suppliers.filter(
            Q(name__icontains=q) |
            Q(contact_person__icontains=q) |
            Q(email__icontains=q) |
            Q(phone__icontains=q)
        )
    return render(request, "pos/supplier_list.html", {"suppliers": suppliers, "q": q})

@login_required

def supplier_create(request):
    form = SupplierForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Supplier created.")
        return redirect("supplier_list")
    return render(request, "pos/supplier_form.html", {"form": form})

@login_required
def supplier_edit(request, pk):
    sup = get_object_or_404(Supplier, pk=pk)
    form = SupplierForm(request.POST or None, instance=sup)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Supplier updated.")
        return redirect("supplier_list")
    return render(request, "pos/supplier_form.html", {"form": form, "supplier": sup})

@login_required
def supplier_delete(request, pk):
    sup = get_object_or_404(Supplier, pk=pk)
    if request.method == "POST":
        sup.delete()
        messages.success(request, "Supplier deleted.")
        return redirect("supplier_list")
    return render(request, "pos/confirm_delete.html", {"object": sup, "type": "Supplier"})

# ---------------- Multi Sale Orders ----------------
from decimal import Decimal
from django.utils import timezone
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseBadRequest
from django.contrib.auth.decorators import login_required, permission_required

from .models import Customer, Product, SaleOrder, SaleOrderItem, Payment
from .forms import SaleOrderForm, SaleOrderItemFormSet


def _parse_sale_dt(s: str):
    """Accept 'YYYY-MM-DD' or 'YYYY-MM-DDTHH:MM' and return aware datetime."""
    if not s:
        return timezone.now()
    try:
        dt = timezone.datetime.strptime(s, "%Y-%m-%dT%H:%M")
    except ValueError:
        d = timezone.datetime.strptime(s, "%Y-%m-%d").date()
        dt = timezone.datetime.combine(d, timezone.datetime.min.time())
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt)
    return dt

@login_required
@permission_required("pos.add_saleorder", raise_exception=True)
@transaction.atomic
def sale_order_create(request):
    """
    Handles GET (render empty form + formset) and POST (save sale order, items,
    optional payment, update stocks, update customer.balance).
    """
    # For GET: render form + empty formset
    if request.method == "GET":
        form = SaleOrderForm()
        formset = SaleOrderItemFormSet(prefix="items")
        return render(request, "pos/product_sale_quick_form.html", {
            "form": form, "formset": formset
        })

    # POST
    form = SaleOrderForm(request.POST)
    formset = SaleOrderItemFormSet(request.POST, prefix="items")

    if not (form.is_valid() and formset.is_valid()):
        return render(request, "pos/product_sale_quick_form.html", {
            "form": form, "formset": formset
        })

    # Build order but don't commit so we can set previous_balance
    order = form.save(commit=False)

    # Use current customer previous balance snapshot (unless user changed it in form)
    cust = order.customer
    prev_balance = getattr(cust, "balance", Decimal("0.00")) or Decimal("0.00")

    # If form supplies previous_balance (editable by user), use it
    if form.cleaned_data.get("previous_balance") is not None:
        prev_balance = form.cleaned_data["previous_balance"]

    order.previous_balance = prev_balance
    order.save()  # get PK for items

    # Process items
    items = formset.save(commit=False)
    if not items:
        formset.non_form_errors = ["Add at least one product."]
        return render(request, "pos/product_sale_quick_form.html", {"form": form, "formset": formset})

    # Validate stock and set defaults
    for it in items:
        it.order = order
        # default unit_price if absent
        if not it.unit_price or it.unit_price == Decimal("0.00"):
            it.unit_price = it.product.unit_price
        # stock check
        if it.product.stock < it.quantity:
            # rollback intentionally via raising ValidationError inside atomic
            raise ValidationError(f"Not enough stock for {it.product.name} (have {it.product.stock})")
        it.save()
        # Deduct stock immediately
        it.product.stock -= it.quantity
        it.product.save()
        # Inventory log
        InventoryLog.objects.create(
            product=it.product, change=-it.quantity,
            reason=InventoryLog.Reason.SALE_CREATE if hasattr(InventoryLog.Reason, "SALE_CREATE") else "SALE_CREATE",
            note=f"Order {order.id}", ref_model="SaleOrder", ref_id=order.id
        )

    # handle deleted objects from formset
    for obj in formset.deleted_objects:
        # If any were created earlier remove (unlikely for create), but include for completeness
        obj.delete()

    # Payment on create (optional)
    pay_amount = form.cleaned_data.get("pay_amount") or Decimal("0.00")
    pay_method = form.cleaned_data.get("pay_method") or order.payment_method
    pay_txn = form.cleaned_data.get("pay_txn") or None

    # If order payment method is CREDIT, force payment to zero
    credit_method_val = getattr(SaleOrder.PaymentMethod, "CREDIT", None)
    if credit_method_val and order.payment_method == credit_method_val:
        pay_amount = Decimal("0.00")

    if pay_amount and pay_amount > 0:
        Payment.objects.create(
            sale_order=order,
            method=pay_method,
            amount=pay_amount,
            transaction_id=pay_txn,
            date=order.sale_date or None
        )

    # Recompute totals (assumes SaleOrder has recalc_totals method)
    if hasattr(order, "recalc_totals"):
        order.recalc_totals(save=True)
    else:
        # fallback compute: set amount_due to sum of items - discounts etc.
        total = sum([(it.unit_price * it.quantity) - (it.discount or Decimal("0.00")) for it in order.items.all()])
        order.amount_due = total
        order.save()

    # Update customer balance: set to order.amount_due (this includes previous_balance if you did that calculation inside recalc_totals)
    # Option used here: new balance = (prev_balance + order.grand_total) - payments so order.amount_due should be remaining
    cust.balance = order.amount_due
    cust.save(update_fields=["balance"])

    # Success -> redirect to order detail
    return redirect("sale_order_detail", pk=order.pk)


@login_required
def sale_order_detail(request, pk):
    order = get_object_or_404(SaleOrder, pk=pk)
    return render(request, "pos/sale_order_detail.html", {"order": order})
@login_required
def sale_order_list(request):
    q = (request.GET.get("q") or "").strip()
    orders = SaleOrder.objects.select_related("customer").order_by("-sale_date")
    if q:
        orders = orders.filter(
            Q(id__icontains=q) |
            Q(customer__name__icontains=q) |
            Q(note__icontains=q)
        )
    return render(request, "pos/sale_order_list.html", {"orders": orders, "q": q})

@login_required
def sale_order_edit(request, pk):
    order = get_object_or_404(SaleOrder, pk=pk)
    form = SaleOrderForm(request.POST or None, instance=order)
    formset = SaleOrderItemFormSet(request.POST or None, instance=order)

    if request.method == "POST":
        if form.is_valid() and formset.is_valid():
            order = form.save(commit=False)
            order.save()
            formset.save()

            order.recalc_totals()
            order.save()

            # Refresh customer balance to new due
            cust = order.customer
            cust.balance = order.amount_due
            cust.save()

            messages.success(request, f"Order #{order.id} updated successfully.")
            return redirect("sale_order_detail", pk=order.id)
        else:
            messages.error(request, "Please fix errors below.")

    return render(
        request, "pos/sale_order_form.html", {"form": form, "formset": formset, "order": order}
    )

@login_required
def sale_order_delete(request, pk):
    order = get_object_or_404(SaleOrder, pk=pk)
    if request.method == "POST":
        order.delete()
        messages.success(request, f"Order #{pk} deleted successfully.")
        return redirect("sale_order_list")
    return render(request, "pos/confirm_delete.html", {"object": order, "type": "Sale Order"})

@login_required
def sale_order_print(request, pk):
    order = get_object_or_404(SaleOrder, pk=pk)
    return render(request, "pos/sale_order_print.html", {"order": order})

@login_required
def sale_order_return(request, order_id):
    order = get_object_or_404(SaleOrder, pk=order_id)
    items = order.items.select_related("product").all()

    if request.method == "POST":
        returned = []
        for item in items:
            qty = int(request.POST.get(f"return_qty_{item.id}", 0))
            if qty > 0 and qty <= item.quantity:
                item.product.stock = (item.product.stock or 0) + qty
                item.product.save(update_fields=["stock"])
                InventoryLog.objects.create(
                    product=item.product,
                    change=qty,
                    reason=InventoryLog.Reason.SALE_RETURN,
                    ref_model="SaleOrder",
                    ref_id=order.id,
                    note=f"Return from order #{order.id}",
                )
                returned.append((item.product.name, qty))

        if returned:
            order.recalc_totals()
            order.save()
            messages.success(
                request, f"Returned: {', '.join([f'{n} x{q}' for n, q in returned])}"
            )
            return redirect("sale_order_detail", pk=order.id)
        else:
            messages.warning(request, "No items selected for return.")

    return render(
        request,
        "pos/sale_order_return_form.html",
        {
            "order": order,
            "items": items,
            "customers": Customer.objects.all(),
            "products": Product.objects.all(),
        },
    )

@login_required
def sale_order_exchange(request, order_id):
    order = get_object_or_404(SaleOrder, pk=order_id)
    items = order.items.select_related("product").all()
    products = Product.objects.filter(stock__gt=0)

    if request.method == "POST":
        returned = []
        for item in items:
            qty = int(request.POST.get(f"return_qty_{item.id}", 0))
            if qty > 0 and qty <= item.quantity:
                item.product.stock = (item.product.stock or 0) + qty
                item.product.save(update_fields=["stock"])
                InventoryLog.objects.create(
                    product=item.product,
                    change=qty,
                    reason=InventoryLog.Reason.SALE_RETURN,
                    ref_model="SaleOrder",
                    ref_id=order.id,
                    note=f"Exchange return from order #{order.id}",
                )
                returned.append((item.product.name, qty))

        new_product_id = request.POST.get("new_product")
        new_qty = int(request.POST.get("new_qty", 0))
        if new_product_id and new_qty > 0:
            new_product = get_object_or_404(Product, pk=new_product_id)
            if (new_product.stock or 0) >= new_qty:
                SaleOrderItem.objects.create(
                    order=order, product=new_product, quantity=new_qty, unit_price=new_product.unit_price
                )
                InventoryLog.objects.create(
                    product=new_product,
                    change=-new_qty,
                    reason=InventoryLog.Reason.EXCHANGE,
                    ref_model="SaleOrder",
                    ref_id=order.id,
                    note=f"Exchange new item for order #{order.id}",
                )
                order.recalc_totals()
                order.save()
                messages.success(
                    request,
                    f"Exchanged: {', '.join([f'{n} x{q}' for n, q in returned])} for {new_product.name} x{new_qty}",
                )
                return redirect("sale_order_detail", pk=order.id)
            else:
                messages.error(request, f"Not enough stock for {new_product.name}.")
        elif returned:
            order.recalc_totals()
            order.save()
            messages.success(
                request, f"Returned: {', '.join([f'{n} x{q}' for n, q in returned])}"
            )
            return redirect("sale_order_detail", pk=order.id)
        else:
            messages.warning(request, "No items selected for exchange.")

    return render(
        request,
        "pos/sale_order_exchange_form.html",
        {
            "order": order,
            "items": items,
            "products": products,
            "customers": Customer.objects.all(),
        },
    )

# ---------------- Payments ----------------
@login_required
def payment_list(request):
    q = (request.GET.get("q") or "").strip()
    method = request.GET.get("method", "")
    qs = Payment.objects.select_related("sale_order").order_by("-date")
    if method:
        qs = qs.filter(method=method)
    if q:
        qs = qs.filter(
            Q(transaction_id__icontains=q) |
            Q(sale_order__id__icontains=q) |
            Q(sale_order__customer__name__icontains=q)
        )
    total = qs.aggregate(total=Sum("amount"))["total"] or 0
    return render(request, "pos/payment_list.html", {"payments": qs, "total": total, "method": method, "q": q})

@login_required
def payment_create(request, order_id):
    order = get_object_or_404(SaleOrder, id=order_id)
    if request.method == "POST":
        form = PaymentForm(request.POST)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.sale_order = order
            payment.save()  # signals will recompute order
            # refresh customer balance
            cust = order.customer
            cust.balance = order.amount_due
            cust.save()
            messages.success(request, "Payment added successfully.")
            return redirect("sale_order_detail", pk=order.id)
    else:
        form = PaymentForm()
    return render(request, "pos/payment_form.html", {"form": form, "order": order})

@login_required
def payments_report(request):
    start = parse_date(request.GET.get("start_date") or "")
    end = parse_date(request.GET.get("end_date") or "")
    method = request.GET.get("method", "")
    qs = Payment.objects.all()
    if start:
        qs = qs.filter(date__date__gte=start)
    if end:
        qs = qs.filter(date__date__lte=end)
    if method:
        qs = qs.filter(method=method)
    total = qs.aggregate(total=Sum("amount"))["total"] or 0
    return render(
        request,
        "pos/payments_report.html",
        {"payments": qs, "total": total, "start_date": start, "end_date": end, "method": method},
    )

# ---------------- Expenses ----------------
@login_required
def expense_list(request):
    q = (request.GET.get("q") or "").strip()
    expenses = Expense.objects.all().order_by("-date")
    if q:
        expenses = expenses.filter(
            Q(title__icontains=q) |
            Q(category__icontains=q) |   # if category is CharField
            Q(notes__icontains=q)
        )
    return render(request, "pos/expense_list.html", {"expenses": expenses, "q": q})

@login_required
def expense_create(request):
    form = ExpenseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Expense added.")
        return redirect("expense_list")
    return render(request, "pos/expense_form.html", {"form": form})

@login_required
def expense_update(request, pk):
    exp = get_object_or_404(Expense, pk=pk)
    form = ExpenseForm(request.POST or None, instance=exp)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Expense updated.")
        return redirect("expense_list")
    return render(request, "pos/expense_form.html", {"form": form, "expense": exp})

@login_required
def expense_delete(request, pk):
    exp = get_object_or_404(Expense, pk=pk)
    if request.method == "POST":
        exp.delete()
        messages.success(request, "Expense deleted.")
        return redirect("expense_list")
    return render(request, "pos/confirm_delete.html", {"object": exp, "type": "Expense"})

# ---------------- AJAX / API ----------------
@login_required
def get_products_by_category(request, category_id):
    products = Product.objects.filter(category_id=category_id).values("id", "name", "unit_price")
    return JsonResponse(list(products), safe=False)

@login_required
def get_product_prices(request, product_id):
    p = get_object_or_404(Product, id=product_id)
    return JsonResponse(
        {
            "unit_price": float(p.unit_price),
            "stock": p.stock,
            "sku": p.sku,
            "reorder_level": p.reorder_level,
        }
    )

@login_required
def api_product_detail(request, pk):
    p = get_object_or_404(Product, pk=pk)
    return JsonResponse(
        {"unit_price": float(p.unit_price), "stock": p.stock, "sku": p.sku, "reorder_level": p.reorder_level}
    )
# in views.py
from django.http import JsonResponse
from .models import Customer, SaleOrder

def api_customer_balance(request, pk):
    try:
        customer = Customer.objects.get(pk=pk)
        last_order = SaleOrder.objects.filter(customer=customer).order_by('-id').first()
        balance = last_order.remaining_balance if last_order else 0
        return JsonResponse({"balance": float(balance)})
    except Customer.DoesNotExist:
        return JsonResponse({"balance": 0})
@login_required
def product_info_api(request, pk):
    """
    Return basic product info used by JS when product selected.
    { unit_price, stock, sku, id, name }
    """
    p = get_object_or_404(Product, pk=pk)
    return JsonResponse({
        "id": p.id,
        "name": p.name,
        "unit_price": float(p.unit_price),
        "stock": int(p.stock),
        "sku": p.sku,
    })


@login_required
def product_search_api(request):
    """
    Optional quick search: /api/products/search/?q=term
    Returns: { results: [{id, name, sku}], ... }
    """
    q = request.GET.get("q", "").strip()
    qs = Product.objects.all()
    if q:
        qs = qs.filter(name__icontains=q)[:20]
    results = [{"id": p.id, "name": p.name, "sku": p.sku} for p in qs]
    return JsonResponse({"results": results})

# ---------------- Profit/Loss export ----------------
@login_required
def export_profit_loss_csv(request):
    today = now().date()
    start = parse_date(request.GET.get("start_date") or str(today - timedelta(days=30)))
    end = parse_date(request.GET.get("end_date") or str(today))

    sales_total = Payment.objects.filter(date__date__gte=start, date__date__lte=end).aggregate(
        total=Sum("amount")
    )["total"] or 0

    purchase_total_expr = ExpressionWrapper(F("quantity") * F("unit_price"), output_field=DecimalField())
    purchases_total = (
        PurchaseItem.objects.filter(order__purchase_date__date__gte=start, order__purchase_date__date__lte=end)
        .aggregate(total=Sum(purchase_total_expr))["total"] or 0
    )

    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = 'attachment; filename="profit_loss.csv"'
    w = csv.writer(resp)
    w.writerow(["Start Date", "End Date", "Total Sales", "Total Purchases", "Profit/Loss"])
    w.writerow([start, end, float(sales_total), float(purchases_total), float(sales_total - purchases_total)])
    return resp

@login_required
def export_profit_loss_excel(request):
    today = now().date()
    start = parse_date(request.GET.get("start_date") or str(today - timedelta(days=30)))
    end = parse_date(request.GET.get("end_date") or str(today))

    sales_total = Payment.objects.filter(date__date__gte=start, date__date__lte=end).aggregate(
        total=Sum("amount")
    )["total"] or 0

    purchase_total_expr = ExpressionWrapper(F("quantity") * F("unit_price"), output_field=DecimalField())
    purchases_total = (
        PurchaseItem.objects.filter(order__purchase_date__date__gte=start, order__purchase_date__date__lte=end)
        .aggregate(total=Sum(purchase_total_expr))["total"] or 0
    )

    wb = Workbook()
    ws = wb.active
    ws.title = "ProfitLoss"
    ws.append(["Start Date", "End Date", "Total Sales", "Total Purchases", "Profit/Loss"])
    ws.append([start, end, float(sales_total), float(purchases_total), float(sales_total - purchases_total)])
    resp = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    resp["Content-Disposition"] = 'attachment; filename="profit_loss.xlsx"'
    wb.save(resp)
    return resp

# ---------------- Customers (CRUD) ----------------
@login_required
def customer_list(request):
    q = (request.GET.get("q") or "").strip()
    customers = Customer.objects.all().order_by("name")
    if q:
        customers = customers.filter(
            Q(name__icontains=q) |
            Q(phone__icontains=q)
        )
    return render(request, "pos/customer_list.html", {"customers": customers, "q": q})

@login_required
def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    return render(request, "pos/customer_detail.html", {"customer": customer})

@login_required
def customer_create(request):
    if request.method == "POST":
        form = CustomerForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("customer_list")
    else:
        form = CustomerForm()
    return render(request, "pos/customer_form.html", {"form": form})

@login_required
def customer_update(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == "POST":
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            return redirect("customer_detail", pk=pk)
    else:
        form = CustomerForm(instance=customer)
    return render(request, "pos/customer_form.html", {"form": form})

@login_required
def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == "POST":
        customer.delete()
        return redirect("customer_list")
    return render(request, "pos/confirm_delete.html", {"type": "customer", "object": customer})

# ---------------- Reports pages ----------------
from django.shortcuts import render
from django.db.models import Sum
from django.utils.timezone import now, timedelta
from django.http import HttpResponse
from django.template.loader import render_to_string
from pos.models import SaleOrder, Customer
from io import BytesIO
from xhtml2pdf import pisa
@login_required
def purchase_report(request):
    return render(request, "pos/purchase_report.html")

@login_required
def profit_loss_report(request):
    return render(request, "pos/profit_loss_report.html")
from django.shortcuts import render, get_object_or_404
from django.db.models import Sum, Q
from django.utils.timezone import now
from datetime import timedelta
from pos.models import SaleOrder, Customer
from django.http import HttpResponse
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def sales_report(request):
    today = now().date()
    filter_type = request.GET.get("filter", "daily")
    customer_id = request.GET.get("customer")

    # Base queryset
    sales = SaleOrder.objects.all().order_by("-sale_date")

    # --- FILTER TYPE ---
    if filter_type == "daily":
        sales = sales.filter(sale_date__date=today)
    elif filter_type == "weekly":
        start = today - timedelta(days=7)
        sales = sales.filter(sale_date__date__gte=start)
    elif filter_type == "monthly":
        start = today.replace(day=1)
        sales = sales.filter(sale_date__date__gte=start)

    # --- CUSTOMER FILTER ---
    selected_customer = None
    if customer_id:
        selected_customer = get_object_or_404(Customer, id=customer_id)
        sales = sales.filter(customer=selected_customer)

    total_sales = sales.aggregate(total=Sum("grand_total"))["total"] or 0
    total_paid = sales.aggregate(total=Sum("amount_paid"))["total"] or 0
    total_due = sales.aggregate(total=Sum("amount_due"))["total"] or 0

        # --- PDF EXPORT ---
    if request.GET.get("pdf") == "1":
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        elements = []

        styles = getSampleStyleSheet()
        title = f"Sales Report - {filter_type.capitalize()}"
        if selected_customer:
            title += f" ({selected_customer.name})"

        elements.append(Paragraph(title, styles['Title']))
        elements.append(Paragraph(f"Date Generated: {today}", styles['Normal']))
        elements.append(Spacer(1, 12))

        # Table Data
        data = [["Invoice #", "Customer", "Date", "Total", "Paid", "Due"]]
        for sale in sales:
            data.append([
                str(sale.id),
                sale.customer.name,
                sale.sale_date.strftime("%Y-%m-%d"),
                f"{sale.grand_total:.2f}",
                f"{sale.amount_paid:.2f}",
                f"{sale.amount_due:.2f}",
            ])

        table = Table(data, colWidths=[60, 120, 80, 60, 60, 60])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0d6efd")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 20))

        summary = f"""
        <b>Total Sales:</b> {total_sales:.2f}<br/>
        <b>Total Paid:</b> {total_paid:.2f}<br/>
        <b>Total Due:</b> {total_due:.2f}
        """
        elements.append(Paragraph(summary, styles['Normal']))

        doc.build(elements)
        buffer.seek(0)
        return HttpResponse(buffer, content_type="application/pdf")


    # --- NORMAL RENDER ---
    customers = Customer.objects.all()
    return render(request, "reports/sales_report.html", {
        "sales": sales,
        "customers": customers,
        "selected_customer": selected_customer,
        "filter_type": filter_type,
        "total_sales": total_sales,
        "total_paid": total_paid,
        "total_due": total_due,
    })


# 🧾 CUSTOMER LEDGER VIEW
def customer_ledger(request, customer_id):
    customer = get_object_or_404(Customer, id=customer_id)
    sales = SaleOrder.objects.filter(customer=customer).order_by("-sale_date")

    total_sales = sales.aggregate(total=Sum("grand_total"))["total"] or 0
    total_paid = sales.aggregate(total=Sum("amount_paid"))["total"] or 0
    total_due = sales.aggregate(total=Sum("amount_due"))["total"] or 0
    if request.GET.get("pdf") == "1":
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        elements = []

        styles = getSampleStyleSheet()
        elements.append(Paragraph(f"Customer Ledger: {customer.name}", styles['Title']))
        elements.append(Paragraph(f"Generated on: {now().strftime('%Y-%m-%d %H:%M')}", styles['Normal']))
        elements.append(Spacer(1, 12))

        data = [["Date", "Invoice #", "Total", "Paid", "Due"]]
        for sale in sales:
            data.append([
                sale.sale_date.strftime("%Y-%m-%d"),
                str(sale.id),
                f"{sale.grand_total:.2f}",
                f"{sale.amount_paid:.2f}",
                f"{sale.amount_due:.2f}",
            ])

        table = Table(data, colWidths=[100, 80, 80, 80, 80])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0d6efd")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 20))

        summary = f"""
        <b>Total Sales:</b> {total_sales:.2f}<br/>
        <b>Total Paid:</b> {total_paid:.2f}<br/>
        <b>Total Due:</b> {total_due:.2f}
        """
        elements.append(Paragraph(summary, styles['Normal']))

        doc.build(elements)
        buffer.seek(0)
        return HttpResponse(buffer, content_type="application/pdf")
from django.template.loader import get_template
from xhtml2pdf import pisa
from io import BytesIO
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from pos.models import Customer, SaleOrder

@login_required
def ledger_report_view(request):
    customers = Customer.objects.all()
    selected_customer = None
    ledger = []

    customer_id = request.GET.get("customer")
    if customer_id:
        selected_customer = Customer.objects.filter(id=customer_id).first()
        if selected_customer:
            # Get all sales for this customer ordered by date
            sales = SaleOrder.objects.filter(customer=selected_customer).order_by("sale_date")

            balance = 0
            for sale in sales:
                balance += sale.amount_due  # running balance
                ledger.append({
                    "date": sale.sale_date.date() if hasattr(sale.sale_date, "date") else sale.sale_date,
                    "invoice_no": getattr(sale, "invoice_no", sale.id),  # fallback to ID if no invoice_no
                    "description": "Sale Invoice",
                    "debit": float(sale.grand_total or 0),
                    "credit": float(sale.amount_paid or 0),
                    "balance": float(balance),
                })

            # --- PDF Export Logic ---
            if "pdf" in request.GET:
                template_path = "reports/ledger_report.html"
                context = {
                    "ledger": ledger,
                    "customers": customers,
                    "selected_customer": selected_customer,
                }

                response = HttpResponse(content_type="application/pdf")
                response["Content-Disposition"] = f'attachment; filename="{selected_customer.name}_ledger.pdf"'

                template = get_template(template_path)
                html = template.render(context)

                pisa_status = pisa.CreatePDF(html, dest=response)
                if pisa_status.err:
                    return HttpResponse("Error generating PDF")

                return response

    return render(request, "reports/ledger_report.html", {
        "customers": customers,
        "selected_customer": selected_customer,
        "ledger": ledger,
    })

# ---------------- Customer balance API ----------------
# pos/views.py
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from decimal import Decimal
from .models import Customer, SaleOrder, Payment

@login_required
def get_customer_balance(request):
    """
    AJAX endpoint to fetch customer's current balance.
    Returns JSON: {"balance": 1234.56}
    """
    customer_id = request.GET.get("customer_id")

    if not customer_id:
        return JsonResponse({"error": "Missing customer_id"}, status=400)

    try:
        customer = Customer.objects.get(pk=customer_id)
    except Customer.DoesNotExist:
        return JsonResponse({"error": "Customer not found"}, status=404)

    # Compute accurate balance:
    # You may have `balance` stored in model, or calculate live from orders/payments
    balance = Decimal("0.00")

    # If your Customer model already stores balance, use that
    if hasattr(customer, "balance"):
        balance = customer.balance
    else:
        # Or compute dynamically from SaleOrders and Payments
        total_sales = (
            SaleOrder.objects.filter(customer=customer)
            .aggregate(total=models.Sum("grand_total"))
            .get("total") or Decimal("0.00")
        )
        total_paid = (
            Payment.objects.filter(sale_order__customer=customer)
            .aggregate(total=models.Sum("amount"))
            .get("total") or Decimal("0.00")
        )
        balance = total_sales - total_paid

    return JsonResponse({"balance": float(balance)})


# ---------------- Purchase Orders (Multi-Item) ----------------
@login_required

@transaction.atomic
def purchase_order_create(request):
    order = PurchaseOrder()
    form = PurchaseOrderForm(request.POST or None, instance=order)
    formset = PurchaseItemFormSet(request.POST or None, instance=order)

    if request.method == "POST":
        if form.is_valid() and formset.is_valid():
            order = form.save(commit=False)
            order.save()
            formset.instance = order
            items = formset.save(commit=False)
            if not items:
                messages.error(request, "Add at least one product line.")
                return render(request, "pos/purchase_order_form.html", {"form": form, "formset": formset})

            for it in items:
                if not it.unit_price or it.unit_price == Decimal("0.00"):
                    it.unit_price = it.product.cost_price or it.product.unit_price
                it.save()  # signals increment stock + log

            order.recalc_totals()
            order.save()
            messages.success(request, f"PO #{order.id} saved.")
            return redirect("purchase_order_detail", pk=order.id)
        messages.error(request, "Please fix errors below.")
    return render(request, "pos/purchase_order_form.html", {"form": form, "formset": formset})

@login_required
def purchase_order_detail(request, pk):
    order = get_object_or_404(PurchaseOrder, pk=pk)
    return render(request, "pos/purchase_order_detail.html", {"order": order})

@login_required
def purchase_order_list(request):
    q = (request.GET.get("q") or "").strip()
    orders = PurchaseOrder.objects.select_related("supplier").order_by("-purchase_date")
    if q:
        orders = orders.filter(
            Q(id__icontains=q) |
            Q(supplier__name__icontains=q) |
            Q(note__icontains=q)
        )
    return render(request, "pos/purchase_order_list.html", {"orders": orders, "q": q})

@login_required

@transaction.atomic
def purchase_order_edit(request, pk):
    order = get_object_or_404(PurchaseOrder, pk=pk)
    form = PurchaseOrderForm(request.POST or None, instance=order)
    formset = PurchaseItemFormSet(request.POST or None, instance=order)

    if request.method == "POST":
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()  # item add/delete -> signals adjust stock
            order.recalc_totals()
            order.save()
            messages.success(request, f"PO #{order.id} updated.")
            return redirect("purchase_order_detail", pk=order.id)
        messages.error(request, "Please fix errors below.")
    return render(
        request, "pos/purchase_order_form.html", {"form": form, "formset": formset, "order": order}
    )

@login_required
def purchase_order_delete(request, pk):
    order = get_object_or_404(PurchaseOrder, pk=pk)
    if request.method == "POST":
        order.delete()  # item deletes trigger stock reversal via signals
        messages.success(request, f"PO #{pk} deleted.")
        return redirect("purchase_order_list")
    return render(request, "pos/confirm_delete.html", {"object": order, "type": "Purchase Order"})
@login_required
def purchase_payment_create(request, order_id):
    po = get_object_or_404(PurchaseOrder, id=order_id)
    if request.method == "POST":
        form = PurchasePaymentForm(request.POST)
        if form.is_valid():
            pay = form.save(commit=False)
            pay.order = po
            pay.save()  # recalc totals via model.save()
            messages.success(request, "Purchase payment recorded.")
            return redirect("purchase_order_detail", pk=po.id)
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = PurchasePaymentForm()
    return render(request, "pos/purchase_payment_form.html", {"form": form, "order": po})
from django.db.models.functions import TruncDate
from django.utils.timezone import now

@login_required
def purchase_payments_report(request):
    start = parse_date(request.GET.get("start_date") or "")
    end = parse_date(request.GET.get("end_date") or "")
    method = request.GET.get("method", "")
    q = (request.GET.get("q") or "").strip()

    qs = PurchasePayment.objects.select_related("order", "order__supplier")
    if start:
        qs = qs.filter(date__date__gte=start)
    if end:
        qs = qs.filter(date__date__lte=end)
    if method:
        qs = qs.filter(method=method)
    if q:
        qs = qs.filter(
            Q(transaction_id__icontains=q) |
            Q(order__id__icontains=q) |
            Q(order__supplier__name__icontains=q)
        )

    total = qs.aggregate(total=Sum("amount"))["total"] or 0
    by_method = qs.values("method").annotate(total=Sum("amount")).order_by("method")

    # last 30 days trend (unchanged)
    today = now().date()
    last_30 = today - timedelta(days=29)
    trend_qs = (
        PurchasePayment.objects.filter(date__date__gte=last_30)
        .annotate(day=TruncDate("date"))
        .values("day").annotate(total=Sum("amount")).order_by("day")
    )
    trend_labels = [x["day"].strftime("%b %d") for x in trend_qs]
    trend_data = [float(x["total"]) for x in trend_qs]

    return render(
        request, "pos/purchase_payments_report.html",
        {
            "payments": qs.order_by("-date"),
            "total": total,
            "by_method": by_method,
            "start_date": start, "end_date": end, "method": method,
            "trend_labels": trend_labels, "trend_data": trend_data,
            "q": q,
        },
    )


@login_required
def export_purchase_payments_csv(request):
    start = parse_date(request.GET.get("start_date") or "")
    end = parse_date(request.GET.get("end_date") or "")
    method = request.GET.get("method", "")

    qs = PurchasePayment.objects.select_related("order", "order__supplier").all()
    if start:
        qs = qs.filter(date__date__gte=start)
    if end:
        qs = qs.filter(date__date__lte=end)
    if method:
        qs = qs.filter(method=method)

    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = 'attachment; filename="purchase_payments.csv"'
    import csv
    w = csv.writer(resp)
    w.writerow(["Date/Time", "PO #", "Supplier", "Method", "Transaction ID", "Amount"])

    for p in qs.order_by("-date"):
        w.writerow([
            p.date.strftime("%Y-%m-%d %H:%M"),
            p.order_id,
            getattr(p.order.supplier, "name", ""),
            p.get_method_display(),
            p.transaction_id or "",
            float(p.amount),
        ])

    # summary row
    total = qs.aggregate(total=Sum("amount"))["total"] or 0
    w.writerow([])
    w.writerow(["", "", "", "", "TOTAL", float(total)])
    return resp


@login_required
def export_purchase_payments_excel(request):
    start = parse_date(request.GET.get("start_date") or "")
    end = parse_date(request.GET.get("end_date") or "")
    method = request.GET.get("method", "")

    qs = PurchasePayment.objects.select_related("order", "order__supplier").all()
    if start:
        qs = qs.filter(date__date__gte=start)
    if end:
        qs = qs.filter(date__date__lte=end)
    if method:
        qs = qs.filter(method=method)

    wb = Workbook()
    ws = wb.active
    ws.title = "PurchasePayments"

    ws.append(["Date/Time", "PO #", "Supplier", "Method", "Transaction ID", "Amount"])
    for p in qs.order_by("-date"):
        ws.append([
            p.date.strftime("%Y-%m-%d %H:%M"),
            p.order_id,
            getattr(p.order.supplier, "name", ""),
            p.get_method_display(),
            p.transaction_id or "",
            float(p.amount),
        ])

    total = qs.aggregate(total=Sum("amount"))["total"] or 0
    ws.append([])
    ws.append(["", "", "", "", "TOTAL", float(total)])

    resp = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    resp["Content-Disposition"] = 'attachment; filename="purchase_payments.xlsx"'
    wb.save(resp)
    return resp
@login_required
def global_search(request):
    q = (request.GET.get("q") or "").strip()

    products = customers = suppliers = sale_orders = purchase_orders = []
    if q:
        products = Product.objects.select_related("category").filter(
            Q(name__icontains=q) | Q(sku__icontains=q) | Q(category__name__icontains=q)
        ).order_by("name")[:50]

        customers = Customer.objects.filter(
            Q(name__icontains=q) | Q(phone__icontains=q)
        ).order_by("name")[:50]

        suppliers = Supplier.objects.filter(
            Q(name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q) | Q(contact_person__icontains=q)
        ).order_by("name")[:50]

        so_q = Q(note__icontains=q) | Q(customer__name__icontains=q)
        if q.isdigit():
            so_q |= Q(id=int(q))
        sale_orders = (
            SaleOrder.objects.select_related("customer")
            .filter(so_q).order_by("-sale_date")[:50]
        )

        po_q = Q(note__icontains=q) | Q(supplier__name__icontains=q)
        if q.isdigit():
            po_q |= Q(id=int(q))
        purchase_orders = (
            PurchaseOrder.objects.select_related("supplier")
            .filter(po_q).order_by("-purchase_date")[:50]
        )

    return render(
        request,
        "pos/search_results.html",
        {
            "q": q,
            "products": products,
            "customers": customers,
            "suppliers": suppliers,
            "sale_orders": sale_orders,
            "purchase_orders": purchase_orders,
        },
    )

@login_required
def global_search_suggest(request):
    q = (request.GET.get("q") or "").strip()
    out = {"products": [], "customers": [], "suppliers": [], "sale_orders": [], "purchase_orders": []}

    if not q:
        return JsonResponse(out)

    # Products
    prod_qs = Product.objects.select_related("category").filter(
        Q(name__icontains=q) | Q(sku__icontains=q) | Q(category__name__icontains=q)
    ).order_by("name")[:5]
    out["products"] = [
        {"id": p.id, "label": f"{p.name} ({p.sku or ''})", "url": f"/products/{p.id}/"}  # change URL if different
        for p in prod_qs
    ]

    # Customers
    cust_qs = Customer.objects.filter(
        Q(name__icontains=q) | Q(phone__icontains=q)
    ).order_by("name")[:5]
    out["customers"] = [
        {"id": c.id, "label": f"{c.name} ({c.phone or ''})", "url": f"/customers/{c.id}/"}
        for c in cust_qs
    ]

    # Suppliers
    sup_qs = Supplier.objects.filter(
        Q(name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q) | Q(contact_person__icontains=q)
    ).order_by("name")[:5]
    out["suppliers"] = [
        {"id": s.id, "label": f"{s.name}", "url": f"/suppliers/"}  # link to list unless you have detail
        for s in sup_qs
    ]

    # Sale Orders (support id search like "123")
    so_q = Q(note__icontains=q) | Q(customer__name__icontains=q)
    if q.isdigit():
        so_q |= Q(id=int(q))
    so_qs = SaleOrder.objects.select_related("customer").filter(so_q).order_by("-sale_date")[:5]
    out["sale_orders"] = [
        {"id": o.id, "label": f"SO #{o.id} – {o.customer.name}", "url": f"/sales/orders/{o.id}/"}  # adjust URL name
        for o in so_qs
    ]

    # Purchase Orders
    po_q = Q(note__icontains=q) | Q(supplier__name__icontains=q)
    if q.isdigit():
        po_q |= Q(id=int(q))
    po_qs = PurchaseOrder.objects.select_related("supplier").filter(po_q).order_by("-purchase_date")[:5]
    out["purchase_orders"] = [
        {"id": o.id, "label": f"PO #{o.id} – {o.supplier.name}", "url": f"/purchases/orders/{o.id}/"}  # adjust
        for o in po_qs
    ]

    return JsonResponse(out)
# views.py
from django.shortcuts import render, redirect
from .forms import QuickProductForm

@login_required

def quick_product_create(request):
    if request.method == "POST":
        form = QuickProductForm(request.POST)
        if form.is_valid():
            product = form.save()
            return redirect("sale_order_create")  # back to sale
    else:
        form = QuickProductForm()
    return render(request, "pos/quick_product_form.html", {"form": form})
# pos/views.py
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from .models import Product

@require_GET
@login_required
def product_info_api(request, pk):
    p = get_object_or_404(Product, pk=pk)
    return JsonResponse({
        "id": p.id,
        "name": p.name,
        "sku": p.sku or "",
        "unit_price": str(p.unit_price or 0),
        "stock": int(p.stock or 0),
    })

@require_GET
@login_required
def product_search_api(request):
    """
    Lightweight JSON search for autocomplete.
    q=needle  -> returns [{id, name, sku, unit_price, stock}, ...]
    """
    q = (request.GET.get("q") or "").strip()
    if not q:
        return JsonResponse({"results": []})

    qs = Product.objects.all()
    # search name/sku/category as needed:
    qs = qs.filter(
        Q(name__icontains=q) |
        Q(sku__icontains=q) |
        Q(category__name__icontains=q)
    ).order_by("name")[:20]
    data = [{
        "id": p.id,
        "name": p.name,
        "sku": getattr(p, "sku", "") or "",
        "unit_price": str(getattr(p, "unit_price", 0)),
        "stock": getattr(p, "stock", 0),
    } for p in qs]
    return JsonResponse({"results": data})
