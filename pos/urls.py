from django.urls import path
from . import views

urlpatterns = [
    # Authentication
    path("", views.user_login, name="login"),
    path("logout/", views.user_logout, name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    # Inventory
    path("inventory/", views.inventory_dashboard, name="inventory_dashboard"),
    path("inventory/logs/", views.inventory_logs, name="inventory_logs"),
    path("inventory/restock/<int:pk>/", views.restock_product, name="restock_product"),
    path("inventory/report/", views.inventory_report, name="inventory_report"),
    path("inventory/export/csv/", views.export_inventory_csv, name="export_inventory_csv"),

    # Categories
    path("categories/", views.category_list, name="category_list"),
    path("categories/add/", views.category_create, name="category_create"),
    path("categories/<int:pk>/edit/", views.category_update, name="category_update"),
    path("categories/<int:pk>/delete/", views.category_delete, name="category_delete"),
    
    # Products
    path("products/", views.product_list, name="product_list"),
    path("products/add/", views.product_create, name="product_create"),
    path("products/<int:pk>/edit/", views.product_update, name="product_update"),
    path("products/<int:pk>/delete/", views.product_delete, name="product_delete"),

    # Suppliers
    path("suppliers/", views.supplier_list, name="supplier_list"),
    path("suppliers/add/", views.supplier_create, name="supplier_create"),
    path("suppliers/<int:pk>/edit/", views.supplier_edit, name="supplier_edit"),
    path("suppliers/<int:pk>/delete/", views.supplier_delete, name="supplier_delete"),

    # Sales Orders
    path("sales/orders/", views.sale_order_list, name="sale_order_list"),
    path("sales/orders/add/", views.sale_order_create, name="sale_order_create"),
    path("sales/orders/<int:pk>/", views.sale_order_detail, name="sale_order_detail"),
    path("sales/orders/<int:pk>/edit/", views.sale_order_edit, name="sale_order_edit"),
    path("sales/orders/<int:pk>/delete/", views.sale_order_delete, name="sale_order_delete"),
    path("sales/orders/<int:pk>/print/", views.sale_order_print, name="sale_order_print"),
    path("sales/orders/<int:order_id>/return/", views.sale_order_return, name="sale_order_return"),
    path("sales/orders/<int:order_id>/exchange/", views.sale_order_exchange, name="sale_order_exchange"),
    
    # Payments
    path("payments/", views.payment_list, name="payment_list"),
    path("payments/add/<int:order_id>/", views.payment_create, name="payment_create"),
    path("payments/report/", views.payments_report, name="payments_report"),
    path("purchases/<int:order_id>/payments/add/", views.purchase_payment_create, name="purchase_payment_create"),

    # Expenses
    path("expenses/", views.expense_list, name="expense_list"),
    path("expenses/add/", views.expense_create, name="expense_create"),
    path("expenses/<int:pk>/edit/", views.expense_update, name="expense_update"),
    path("expenses/<int:pk>/delete/", views.expense_delete, name="expense_delete"),

    # Reports
    path("reports/profit-loss/csv/", views.export_profit_loss_csv, name="export_profit_loss_csv"),
    path("reports/profit-loss/excel/", views.export_profit_loss_excel, name="export_profit_loss_excel"),
    path("reports/purchase/", views.purchase_report, name="purchase_report"),
    path("reports/profit-loss/", views.profit_loss_report, name="profit_loss_report"),
     path("reports/sales/", views.sales_report, name="sales_report"),
    path("reports/ledger/", views.ledger_report_view, name="ledger_report"),
    # Customers
    path("customers/", views.customer_list, name="customer_list"),
    path("customers/new/", views.customer_create, name="customer_create"),
    path("customers/<int:pk>/", views.customer_detail, name="customer_detail"),
    path("customers/<int:pk>/edit/", views.customer_update, name="customer_update"),
    path("customers/<int:pk>/delete/", views.customer_delete, name="customer_delete"),

    # AJAX / APIs
    path("get-product-prices/<int:product_id>/", views.get_product_prices, name="get_product_prices"),
    path("api/products/<int:pk>/", views.api_product_detail, name="api_product_detail"),
    path("api/customer/<int:pk>/balance/", views.api_customer_balance, name="api_customer_balance"),
    path("pos/api/product/<int:pk>/info/", views.product_info_api, name="product_info_api"),
    path("api/products/search/", views.product_search_api, name="product_search_api"),

    # Purchases
    path("purchases/orders/", views.purchase_order_list, name="purchase_order_list"),
    path("purchases/orders/add/", views.purchase_order_create, name="purchase_order_create"),
    path("purchases/orders/<int:pk>/", views.purchase_order_detail, name="purchase_order_detail"),
    path("purchases/orders/<int:pk>/edit/", views.purchase_order_edit, name="purchase_order_edit"),
    path("purchases/orders/<int:pk>/delete/", views.purchase_order_delete, name="purchase_order_delete"),

    # Reports & Exports
    path("reports/purchase-payments/", views.purchase_payments_report, name="purchase_payments_report"),
    path("reports/purchase-payments/export/csv/", views.export_purchase_payments_csv, name="export_purchase_payments_csv"),
    path("reports/purchase-payments/export/excel/", views.export_purchase_payments_excel, name="export_purchase_payments_excel"),

    # Global Search
    path("search/", views.global_search, name="global_search"),
    path("api/search/suggest/", views.global_search_suggest, name="global_search_suggest"),
]
