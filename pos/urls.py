from django.urls import path
from . import views

urlpatterns = [
    # ------------------
    # Authentication
    # ------------------
    path("", views.user_login, name="login"),
    path("logout/", views.user_logout, name="logout"),

    # ------------------
    # Dashboard
    # ------------------
    path("dashboard/", views.dashboard, name="dashboard"),

    # ------------------
    # Sidebar pages
    # ------------------
    path("inventory/", views.inventory_dashboard, name="inventory_dashboard"),
    path("products-dashboard/", views.products_dashboard, name="products_dashboard"),
    path("customers-dashboard/", views.customers_dashboard, name="customers_dashboard"),

    # ------------------
    # Categories
    # ------------------
    path("categories/", views.category_list, name="category_list"),
    path("categories/create/", views.category_create, name="category_create"),
    path("categories/update/<int:pk>/", views.category_update, name="category_update"),
    path("categories/delete/<int:pk>/", views.category_delete, name="category_delete"),

    # ------------------
    # Products
    # ------------------
    path("products/", views.product_list, name="product_list"),
    path("products/create/", views.product_create, name="product_create"),
    path("products/update/<int:pk>/", views.product_update, name="product_update"),
    path("products/delete/<int:pk>/", views.product_delete, name="product_delete"),

    # ------------------
    # Customers
    # ------------------
    path("customers/", views.customer_list, name="customer_list"),
    path("customers/create/", views.customer_create, name="customer_create"),
    path("customers/update/<int:pk>/", views.customer_update, name="customer_update"),
    path("customers/delete/<int:pk>/", views.customer_delete, name="customer_delete"),

    # ------------------
    # Sales
    # ------------------
    path("sales/", views.sale_list, name="sale_list"),
    path("sales/create/", views.sale_create, name="sale_create"),
    path("sales/update/<int:pk>/", views.sale_update, name="sale_update"),
    path("sales/delete/<int:pk>/", views.sale_delete, name="sale_delete"),
    path("sales/<int:pk>/", views.sale_detail, name="sale_detail"),

    # Printing & Invoice
    path("sales/print/<int:pk>/", views.sale_print, name="sale_print"),
    path("sales/<int:pk>/invoice/", views.sale_invoice_pdf, name="sale_invoice_pdf"),

    # Reports
    path("sales/report/", views.sales_report, name="sales_report"),


    # ------------------
    # Customer Display
    # ------------------
    path("customer-display/", views.customer_display, name="customer_display"),
    # Inventory Report
path("inventory/report/", views.inventory_report, name="inventory_report"),

]
