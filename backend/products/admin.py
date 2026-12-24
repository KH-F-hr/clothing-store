from django.contrib import admin
from .models import (
    Category,
    Product,
    ProductImage,
    ProductVariant,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    inlines = [ProductVariantInline, ProductImageInline]

    list_display = (
        "id",
        "name",
        "category",
        "price",
        "is_active",
        "created_at",
    )

    list_filter = ("category", "is_active")
    search_fields = ("name", "description")
    ordering = ("-created_at",)