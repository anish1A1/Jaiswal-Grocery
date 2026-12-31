from django.contrib import admin

#lets you add pack sizes inline right inside the Product admin page:

from .models import Category, Product, ProductImage, ProductVarient

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 2
    
class ProductVariantInline(admin.TabularInline):
    model = ProductVarient
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "display_order", "is_active"]
    list_editable = ["display_order", "is_active"]
    
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "brand", "category", "is_active"]
    list_filter = ["category", "is_active"]
    search_fields = ["name", "brand"]
    inlines = [ProductVariantInline, ProductImageInline]