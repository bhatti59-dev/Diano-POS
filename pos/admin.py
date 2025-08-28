from django.contrib import admin
from .models import Category, Product
from .models import Slide
admin.site.register(Slide)

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'category', 'name', 'unit', 'cost_price', 'stock')
    list_filter = ('category', 'unit')
    search_fields = ('name',)
