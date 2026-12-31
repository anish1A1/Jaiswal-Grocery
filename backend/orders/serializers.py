from decimal import Decimal
from django.db import transaction
from django.db import transaction
from django.db.models import F
from rest_framework import serializers
from authentication.models import UserAddress
from catalog.models import ProductVarient
from .models import Order, OrderItem
from django.conf import settings


class OrderItemReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = [
            "id",
            "variant",
            "product_name",
            "pack_label",
            "unit_price",
            "quantity",
            "line_total",
        ]

class OrderReadSerializer(serializers.ModelSerializer):
    items = OrderItemReadSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    payment_method_display = serializers.CharField(source="get_payment_method_display", read_only=True)
    assigned_to_name = serializers.CharField(source="assigned_to.get_full_name", read_only=True)
    
    class Meta:
        model = Order
        fields = [
            "id",
            "order_number",
            "recipient_name",
            "recipient_phone",
            "ward_or_area",
            "delivery_address",
            "landmark",
            "delivery_notes",
            "assigned_to",
            "assigned_to_name",
            "status",
            "status_display",
            "payment_method",
            "payment_method_display",
            "payment_status",
            "subtotal",
            "delivery_fee",
            "total_amount",
            "delivered_at",
            "cancelled_at",
            "cancellation_reason",
            "items",
            "created_at",
            "updated_at",
        ]
        
class CartItemInputSerializer(serializers.Serializer):
    variant_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1, max_value=100)
    
class OrderCreateSerializer(serializers.Serializer):
    address_id = serializers.UUIDField(required=False, allow_null=True)
    recipient_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    recipient_phone = serializers.CharField(max_length=15, required=False, allow_blank=True)
    ward_or_area = serializers.CharField(max_length=100, required=False, allow_blank=True)
    delivery_address = serializers.CharField(required=False, allow_blank=True)
    landmark = serializers.CharField(max_length=150, required=False, allow_blank=True)
    delivery_notes = serializers.CharField(required=False, allow_blank=True, default="")
    payment_method = serializers.ChoiceField(
        choices=Order.PaymentMethod.choices, default=Order.PaymentMethod.COD
    )
    items = CartItemInputSerializer(many=True, allow_empty=False)
    
    def validate(self, attrs):
        user = self.context["request"].user
        address_id = attrs.get("address_id")
        
        # check if address_id is provided, then validate it belongs to the user
        if address_id:
            saved_address = UserAddress.objects.filter(id=address_id, user=user).first()
            if not saved_address:
                raise serializers.ValidationError(
                    {"address_id": "Saved address not found."}
                )
            attrs["recipient_name"] = attrs.get("recipient_name") or saved_address.recipient_name
            attrs["recipient_phone"] = attrs.get("recipient_phone") or saved_address.recipient_phone
            attrs["ward_or_area"] = attrs.get("ward_or_area") or saved_address.ward_or_area
            attrs["delivery_address"] = attrs.get("delivery_address") or saved_address.street_address
            attrs["landmark"] = attrs.get("landmark") or saved_address.landmark
        else:
            if not attrs.get("delivery_address", "").strip():
                raise serializers.ValidationError(
                    {"delivery_address": "Provide either a saved address_id or a delivery_address."}
                )
            attrs["recipient_name"] = (
                attrs.get("recipient_name") or getattr(user, "full_name", "") or user.phone
            )
            attrs["recipient_phone"] = attrs.get("recipient_phone") or user.phone

        return attrs
    
    def create(self, validated_data):
        user = self.context["request"].user
        raw_items = validated_data.pop("items")
        validated_data.pop("address_id", None)  # Remove address_id as it's not a field in Order. Only needed delivery address 
          
        # merge duplicate variant_id if any
        # This is important because the frontend might send duplicate variant_id with different quantities, and we want to sum them up to avoid creating multiple OrderItems for the same variant.
        merged_quantities  = {}
        for item in raw_items:
            vid = item["variant_id"]
            merged_quantities[vid] = merged_quantities.get(vid, 0) + item["quantity"]  
        
        
        # Fetch the ProductVarient instances and lock them for update to prevent race conditions during concurrent checkouts. This ensures that the stock levels are accurately checked and updated.
        
        with transaction.atomic():
            # Deterministic ordering by ID prevents deadlocks under concurrent checkouts
            variants = list(
                ProductVarient.objects.select_for_update()
                .select_related("product")
                .filter(                
                        # only fetch the variants that are in the cart and are active, along with their associated products being active.
                    id__in=merged_quantities.keys(),
                    is_active=True,
                    product__is_active=True,
                )
                .order_by("id")
            )

            varient_map = {var.id : var for var in variants}   
            #store the varient in dict with key as id and value as varient object for easy access.
            
            if len(varient_map) != len(merged_quantities):    
                # this means some of the variant_ids in the cart are invalid or inactive, so we raise a validation error.
                raise serializers.ValidationError(
                    {"items": "Some of the selected items are unavailable or inactive right now."}
                )
            sub_total = Decimal("0.00")
            variants_to_update = []
            order_items_to_create = []
            
            for vid, qty in merged_quantities.items():
                variant = varient_map[vid]
                if variant.stock_quantity < qty:
                    raise serializers.ValidationError(
                        {
                            "items": (
                                f"Insufficient stock for {variant.product.name} "
                                f"({variant.pack_label}). Available: {variant.stock_quantity}."
                            )
                        }
                    )
                line_total = variant.selling_price * qty
                sub_total += line_total
                
                # Safe in-memory decrement since row is locked via select_for_update()
                variant.stock_quantity -= qty
                variants_to_update.append(variant)
                
                full_name = f"{variant.product.brand} {variant.product.name}".strip()
                
                order_items_to_create.append( 
                #we are creating the OrderItem instances in memory and will bulk create them later to avoid multiple database hits.
                    OrderItem(
                        variant = variant,
                        product_name = full_name,
                        pack_label = variant.pack_label,
                        unit_price=variant.selling_price,
                        quantity=qty,
                        line_total=line_total,
                    )
                )
                
            # Bulk update the stock quantities of the variants
            # Single batched SQL UPDATE instead of 1 query per item
            
            # variants_to_update is a list of ProductVarient instances with updated stock_quantity values. The bulk_update method will generate a single SQL UPDATE statement that updates the stock_quantity for all the variants in the list, which is more efficient than updating each variant individually.
            
            ProductVarient.objects.bulk_update(variants_to_update, ["stock_quantity"])
            
            # Dellivery fee calculation logic
            free_delivery_min = Decimal(str(getattr(settings, "FREE_DELIVERY_MIN_AMOUNT", "500.00"))) # set default 500 if not set in settings.py
            standard_delivery_fee = Decimal(str(getattr(settings, "STANDARD_DELIVERY_FEE", "50.00")))
            delivery_fee = Decimal("0.00") if sub_total >= free_delivery_min else standard_delivery_fee
            
            total_amount = sub_total + delivery_fee
            
            payment_status = (
                # if payment is done in credit i.e. khata, then we mark the payment status as PAID, else UNPAID for COD / QR.
                Order.PaymentStatus.PAID
                if validated_data.get("payment_method") == Order.PaymentMethod.KHATA
                else Order.PaymentStatus.UNPAID
            )
            
            order = Order.objects.create(
                user=user,
                recipient_name=validated_data["recipient_name"],
                recipient_phone=validated_data["recipient_phone"],
                ward_or_area=validated_data.get("ward_or_area", ""),
                delivery_address=validated_data["delivery_address"],
                landmark=validated_data.get("landmark", ""),
                delivery_notes=validated_data.get("delivery_notes", ""),
                payment_method=validated_data["payment_method"],
                payment_status=payment_status,
                subtotal=sub_total,
                delivery_fee=delivery_fee,
                total_amount=total_amount,
            )
            
            for order_item in order_items_to_create:
                order_item.order = order  # Associate the OrderItem with the newly created Order
                
            OrderItem.objects.bulk_create(order_items_to_create)
        
        return order

"""

Why This Query Profile Is Optimal

No matter whether a customer buys 1 item or 30 items in a single order, create() executes a fixed 5 SQL queries total:
1. SELECT + FOR UPDATE on ProductVariant joined with Product
2. UPDATE all variant stock counts in one bulk_update
3. INSERT into Order
4. INSERT all OrderItem rows in one bulk_create
5. (Optional) 1 SELECT on UserAddress if address_id was provided
"""
