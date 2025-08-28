from decimal import Decimal
import io
from datetime import timedelta

from django import forms
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Sum, Q
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.template.loader import get_template
from django.utils import timezone
from django.utils.dateparse import parse_date
from xhtml2pdf import pisa

from .models import Category, Product, Customer, Sale, Slide
from .utils import print_sale_receipt


# -------------------------------
# Authentication
# -------------------------------
def user_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("dashboard")
        messages.error(request, "Invalid username or password")
    return render(request, "pos/login.html")


def user_logout(request):
    logout(request)
    return redirect("login")


# -------------------------------
# Dashboard
# -------------------------------
@login_required
def dashboard(request):
    total_products = Product.objects.count()
    total_categories = Category.objects.count()
    total_customers = Customer.objects.count()
    total_sales = Sale.objects.count()
    total_revenue = Sale.objects.aggregate(Sum("total_price"))["total_price__sum"] or 0

    context = {
        "total_products": total_products,
        "total_categories": total_categories,
        "total_customers": total_customers,
        "total_sales": total_sales,
        "total_revenue": total_revenue,
    }
    return render(request, "pos/dashboard.html", context)
from django.db.models import Count

@login_required
def inventory_report(request):
    categories = Category.objects.prefetch_related("products").all()

    # Build data for chart
    labels = []
    data = []
    for cat in categories:
        labels.append(cat.name)
        # use related_name = "products"
        total_stock = sum(p.stock for p in cat.products.all())
        data.append(total_stock)

    total_items = sum(data)

    return render(request, "pos/inventory_report.html", {
        "labels": labels,
        "data": data,
        "total_items": total_items,
    })


# -------------------------------
# Inventory / Products / Customers Dashboards
# -------------------------------
@login_required
def inventory_dashboard(request):
    categories = Category.objects.all().order_by("name")
    products = Product.objects.select_related("category").all().order_by("name")

    # Low stock alert (threshold = 5 units)
    low_stock = products.filter(stock__lte=5)

    total_products = products.count()
    total_categories = categories.count()

    return render(request, "pos/inventory_dashboard.html", {
        "categories": categories,
        "products": products,
        "low_stock": low_stock,
        "total_products": total_products,
        "total_categories": total_categories,
    })



@login_required
def products_dashboard(request):
    return render(request, "pos/products_dashboard.html")


@login_required
def customers_dashboard(request):
    customers = Customer.objects.all().order_by("name")
    return render(request, "pos/customers_dashboard.html", {"customers": customers})


# -------------------------------
# Forms
# -------------------------------
class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["category", "name", "unit", "cost_price", "price", "stock"]


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ["name", "email", "phone", "address"]


class SaleForm(forms.ModelForm):
    class Meta:
        model = Sale
        fields = ["customer", "product", "quantity", "unit_price"]

    def clean_unit_price(self):
        val = self.cleaned_data.get("unit_price") or Decimal("0.00")
        if val < Decimal("0.00"):
            raise forms.ValidationError("Unit price cannot be negative.")
        return val

    def clean_quantity(self):
        qty = self.cleaned_data.get("quantity") or 0
        if qty <= 0:
            raise forms.ValidationError("Quantity must be greater than zero.")
        return qty

    def clean(self):
        cleaned = super().clean()
        product = cleaned.get("product")
        quantity = cleaned.get("quantity")
        if product and quantity:
            if self.instance.pk is None and product.stock < quantity:
                raise forms.ValidationError(
                    f"Not enough stock for {product.name}. Available: {product.stock}."
                )
        return cleaned


# -------------------------------
# Category CRUD
# -------------------------------
@login_required
def category_list(request):
    categories = Category.objects.all().order_by("name")
    return render(request, "pos/category_list.html", {"categories": categories})


@login_required
def category_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Category created.")
            return redirect("category_list")
    else:
        form = CategoryForm()
    return render(request, "pos/category_form.html", {"form": form})


@login_required
def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, "Category updated.")
            return redirect("category_list")
    else:
        form = CategoryForm(instance=category)
    return render(request, "pos/category_form.html", {"form": form, "category": category})


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        category.delete()
        messages.success(request, "Category deleted.")
        return redirect("category_list")
    return render(request, "pos/category_confirm_delete.html", {"category": category})


# -------------------------------
# Product CRUD
# -------------------------------
@login_required
def product_list(request):
    products = Product.objects.select_related("category").all().order_by("name")
    return render(request, "pos/product_list.html", {"products": products})


@login_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Product created.")
            return redirect("product_list")
    else:
        form = ProductForm()
    return render(request, "pos/product_form.html", {"form": form})


@login_required
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Product updated.")
            return redirect("product_list")
    else:
        form = ProductForm(instance=product)
    return render(request, "pos/product_form.html", {"form": form, "product": product})


@login_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        product.delete()
        messages.success(request, "Product deleted.")
        return redirect("product_list")
    return render(request, "pos/product_confirm_delete.html", {"product": product})


# -------------------------------
# Customer CRUD
# -------------------------------
@login_required
def customer_list(request):
    customers = Customer.objects.all().order_by("name")
    return render(request, "pos/customer_list.html", {"customers": customers})


@login_required
def customer_create(request):
    if request.method == "POST":
        form = CustomerForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Customer created.")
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
            messages.success(request, "Customer updated.")
            return redirect("customer_list")
    else:
        form = CustomerForm(instance=customer)
    return render(request, "pos/customer_form.html", {"form": form, "customer": customer})


@login_required
def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == "POST":
        customer.delete()
        messages.success(request, "Customer deleted.")
        return redirect("customer_list")
    return render(request, "pos/customer_confirm_delete.html", {"customer": customer})


# -------------------------------
# Sales (CRUD + Reports + Printing)
# -------------------------------
@login_required
def sale_list(request):
    sales = Sale.objects.select_related("customer", "product").all()

    # Filters
    customer_name = request.GET.get("customer", "").strip()
    product_name  = request.GET.get("product", "").strip()
    start_date    = request.GET.get("start_date", "")
    end_date      = request.GET.get("end_date", "")

    if customer_name:
        sales = sales.filter(customer__name__icontains=customer_name)
    if product_name:
        sales = sales.filter(product__name__icontains=product_name)
    if start_date:
        sales = sales.filter(sale_date__date__gte=parse_date(start_date))
    if end_date:
        sales = sales.filter(sale_date__date__lte=parse_date(end_date))

    total_revenue = sales.aggregate(total=Sum("total_price"))["total"] or 0

    return render(request, "pos/sale_list.html", {
        "sales": sales,
        "total_revenue": total_revenue,
        "customer_name": customer_name,
        "product_name": product_name,
        "start_date": start_date,
        "end_date": end_date,
    })


@login_required
@permission_required("pos.add_sale", raise_exception=True)
def sale_create(request):
    if request.method == "POST":
        form = SaleForm(request.POST)
        if form.is_valid():
            sale = form.save(commit=False)
            if not sale.unit_price or sale.unit_price == Decimal("0.00"):
                sale.unit_price = sale.product.price
            sale.save()

            # Print receipt
            print_sale_receipt(sale)

            messages.success(request, "Sale recorded & receipt printed.")
            return redirect("sale_list")
    else:
        form = SaleForm()
    return render(request, "pos/sale_form.html", {"form": form})


@login_required
@permission_required("pos.change_sale", raise_exception=True)
def sale_update(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    if request.method == "POST":
        form = SaleForm(request.POST, instance=sale)
        if form.is_valid():
            form.save()
            messages.success(request, "Sale updated successfully.")
            return redirect("sale_list")
    else:
        form = SaleForm(instance=sale)
    return render(request, "pos/sale_form.html", {"form": form, "sale": sale})


@login_required
@permission_required("pos.delete_sale", raise_exception=True)
def sale_delete(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    if request.method == "POST":
        sale.delete()
        messages.success(request, f"Sale #{pk} deleted successfully.")
        return redirect("sale_list")
    return render(request, "pos/sale_confirm_delete.html", {"sale": sale})


@login_required
def sale_detail(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    return render(request, "pos/sale_detail.html", {"sale": sale})


@login_required
def sale_print(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    if print_sale_receipt(sale):
        messages.success(request, f"Receipt printed for Sale #{sale.id}.")
    else:
        messages.error(request, "Failed to print receipt. Check printer connection.")
    return redirect("sale_list")


@login_required
def sale_invoice_pdf(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    template_path = "pos/sale_invoice.html"
    context = {"sale": sale}

    template = get_template(template_path)
    html = template.render(context)

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="invoice_{sale.id}.pdf"'
    pisa_status = pisa.CreatePDF(html, dest=response, encoding="UTF-8")

    if pisa_status.err:
        return HttpResponse("We had some errors <pre>" + html + "</pre>")
    return response


@login_required
def sales_report(request):
    end = timezone.now().date()
    start = end - timedelta(days=29)

    # Sum revenue by day
    daily = (
        Sale.objects.filter(sale_date__date__gte=start, sale_date__date__lte=end)
        .annotate(day=TruncDate("sale_date"))
        .values("day")
        .order_by("day")
        .annotate(total=Sum("total_price"))
    )

    # Build full series (include zero-sales days)
    day_index = {row["day"]: row["total"] for row in daily}
    labels = []
    data = []
    cur = start
    while cur <= end:
        labels.append(cur.strftime("%Y-%m-%d"))
        data.append(float(day_index.get(cur, 0) or 0))
        cur += timedelta(days=1)

    total_30d = sum(data)

    return render(request, "pos/sales_report.html", {
        "labels": labels,
        "data": data,
        "start": start,
        "end": end,
        "total_30d": total_30d,
    })


# -------------------------------
# Customer Display (Slideshow)
# -------------------------------
def customer_display(request):
    slides = Slide.objects.filter(is_active=True)
    return render(request, "pos/customer_display.html", {"slides": slides})
