from django.contrib import admin

from .models import Order, OrderItem, Product, Vendor


@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = ["business_name", "user", "is_active", "created_at"]
    search_fields = ["business_name", "user__username"]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "sku", "vendor", "price", "stock", "is_low_stock", "is_active"]
    list_filter = ["is_active", "vendor"]
    search_fields = ["name", "sku"]

    @admin.display(boolean=True)
    def is_low_stock(self, obj):
        return obj.is_low_stock


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ["unit_price"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "customer", "status", "total_amount", "created_at"]
    list_filter = ["status"]
    inlines = [OrderItemInline]