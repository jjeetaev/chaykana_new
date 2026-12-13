from django.contrib import admin
from .models import Category, Product, Review, Order, OrderItem, TelegramConfig, PromoCode


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "icon", "order", "created"]
    list_editable = ["order"]
    search_fields = ["name"]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "price", "weight", "rating", "is_popular", "is_combo", "is_active"]
    list_filter = ["category", "is_popular", "is_combo", "is_active"]
    list_editable = ["price", "is_popular", "is_active"]
    search_fields = ["title", "description"]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["product", "author_name", "stars", "created"]
    list_filter = ["stars", "created"]
    search_fields = ["author_name", "text", "product__title"]


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ["product_title", "quantity", "price"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "customer_name", "customer_phone", "total_price", "payment_method", "delivery_type", "status", "telegram_sent", "created_at"]
    list_filter = ["status", "payment_method", "delivery_type", "telegram_sent", "created_at"]
    list_editable = ["status"]
    search_fields = ["customer_name", "customer_phone", "delivery_address", "promo_code"]
    inlines = [OrderItemInline]


@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = ["code", "discount_type", "discount_value", "min_order_amount", "used_count", "max_uses", "is_active", "valid_until"]
    list_editable = ["is_active"]
    search_fields = ["code"]
    list_filter = ["discount_type", "is_active"]


@admin.register(TelegramConfig)
class TelegramConfigAdmin(admin.ModelAdmin):
    list_display = ["__str__", "chat_id", "mbank_number", "odengi_number", "megapay_number", "is_active", "updated_at"]
