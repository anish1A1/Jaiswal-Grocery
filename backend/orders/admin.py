from django.contrib import admin
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ["variant", "product_name", "pack_label", "unit_price", "quantity", "line_total"]
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        "order_number",
        "recipient_name",
        "ward_or_area",
        "total_amount",
        "payment_method",
        "payment_status",
        "status",
        "assigned_to",
        "created_at",
    ]
    list_filter = ["status", "payment_method", "payment_status", "created_at"]
    search_fields = ["order_number", "recipient_name", "recipient_phone", "ward_or_area"]
    readonly_fields = [
        "order_number",
        "subtotal",
        "delivery_fee",
        "total_amount",
        "delivered_at",
        "cancelled_at",
        "created_at",
    ]
    inlines = [OrderItemInline]
