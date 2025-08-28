Quick instructions (Django):

1) Place the 'templates' folder at your project root (same folder as manage.py), or adjust TEMPLATES['DIRS'] accordingly.

   settings.py:
   -----------------
   from pathlib import Path
   BASE_DIR = Path(__file__).resolve().parent.parent
   TEMPLATES = [
       {
           'BACKEND': 'django.template.backends.django.DjangoTemplates',
           'DIRS': [BASE_DIR / 'templates'],
           'APP_DIRS': True,
           'OPTIONS': { 'context_processors': [
               'django.template.context_processors.debug',
               'django.template.context_processors.request',
               'django.contrib.auth.context_processors.auth',
               'django.contrib.messages.context_processors.messages',
           ]},
       },
   ]

   STATIC_URL = '/static/'
   # optional during development:
   STATICFILES_DIRS = [BASE_DIR / 'static']

2) Wire URLs:

   diano_pos/urls.py:
   -----------------
   from django.contrib import admin
   from django.urls import path, include

   urlpatterns = [
       path('admin/', admin.site.urls),
       path('', include('pos.urls')),         # main dashboard
       path('inventory/', include('inventory.urls')),  # if you have an 'inventory' app
   ]

   pos/urls.py:
   -----------------
   from django.urls import path
   from . import views
   urlpatterns = [
       path('', views.dashboard, name='dashboard'),
       path('products/', views.product_list, name='product_list'),
   ]

   pos/views.py:
   -----------------
   from django.shortcuts import render
   def dashboard(request):
       return render(request, 'pos/dashboard.html')

   def product_list(request):
       return render(request, 'pos/product_list.html', {'products': []})

   inventory/urls.py (optional):
   -----------------
   from django.urls import path
   from . import views
   urlpatterns = [
       path('', views.inventory_dashboard, name='inventory_dashboard'),
   ]

   inventory/views.py:
   -----------------
   from django.shortcuts import render
   def inventory_dashboard(request):
       return render(request, 'inventory/dashboard.html')

3) Run locally:
   -----------------
   # Windows PowerShell
   python -m venv .venv
   Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install django
   python manage.py migrate
   python manage.py runserver
