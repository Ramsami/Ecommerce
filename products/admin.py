from django.contrib import admin
from .models import Category, Product, ProductQuestion


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}
    list_display = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("title",)}
    list_display = ("title", "category", "price_cents", "inventory", "is_active")
    list_filter = ("category", "is_active")
    search_fields = ("title", "description")


@admin.register(ProductQuestion)
class ProductQuestionAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "question", "created_at")

# Register your models here.
