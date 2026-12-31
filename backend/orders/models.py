from django.db import models

# Create your models here.
import uuid
from decimal import Decimal
from django.utils import timezone
from catalog.models import ProductVarient
from django.conf import settings


def generate_order_number():
    date_part = timezone.now().strftime("%d%m%d")
    random_part = uuid.uuid4().hex[:4].upper()
    return f"JG-{date_part}-{random_part}"

class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        PACKING = "packing", "Packing"
        OUT_FOR_DELIVERY = "out_for_delivery", "Out for Delivery"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    class PaymentMethod(models.TextChoices):
        COD = "cod", "Cash on Delivery"
        QR = "qr", "QR / Digital Wallet"
        KHATA = "khata", "Shop Credit (Khata)"

    class PaymentStatus(models.TextChoices):
        UNPAID = "unpaid", "Unpaid"
        PAID = "paid", "Paid"
        CREDIT = "credit", "Added to Khata"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_number = models.CharField(
        max_length=25, unique=True, default=generate_order_number, editable=False
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    
    # Delivery Snapshot (frozen at checkout even if UserAddress is edited/deleted later)
    recipient_name = models.CharField(max_length=150)
    recipient_phone = models.CharField(max_length=15)
    ward_or_area = models.CharField(max_length=100, blank=True)
    delivery_address = models.TextField()
    landmark = models.CharField(max_length=150, blank=True)
    delivery_notes = models.TextField(blank=True)

    # Delivery & Lifecycle Tracking
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_deliveries",
    )
    delivered_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.CharField(max_length=255, blank=True)
    # Status & Payment
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    payment_method = models.CharField(
        max_length=15, choices=PaymentMethod.choices, default=PaymentMethod.COD
    )
    payment_status = models.CharField(
        max_length=15, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID
    )
    
     # Financials (calculated strictly on backend)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
        ]

    def __str__(self):
        return f"{self.order_number} - {self.recipient_name}"
    
class OrderItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    variant = models.ForeignKey(
        ProductVarient, on_delete=models.PROTECT, related_name="order_items"
    )

    # Item Snapshots at time of purchase
    product_name = models.CharField(max_length=200)
    pack_label = models.CharField(max_length=50)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()
    line_total = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.product_name} ({self.pack_label}) x {self.quantity}"