from django.shortcuts import render
from django.db import transaction
from django.db import models
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from catalog.models import ProductVarient
from .models import Order
from .serializers import OrderCreateSerializer, OrderReadSerializer


# Create your views here.

class OrderViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]
    filterset_fields = ["status", "payment_method", "payment_status", "assigned_to"]
    search_fields = ["order_number", "recipient_name", "recipient_phone", "ward_or_area"]
    ordering_fields = ["created_at", "total_amount"]
    
    def get_queryset(self):
        base_qs = Order.objects.select_related("user", "assigned_to").prefetch_related("items")
        if self.request.user.is_staff:      # pyright: ignore[reportAttributeAccessIssue]
            return base_qs
        return base_qs.filter(user=self.request.user)
    
    def get_serializer_class(self):
        if self.action == "create":
            return OrderCreateSerializer
        return OrderReadSerializer

    # Custom create method to handle order creation with atomic transaction and proper serialization
    # we need to send the order data back to the frontend after creation, so we use OrderReadSerializer for that.
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        read_serializer = OrderReadSerializer(order, context={"request": request})
        return Response(read_serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        order = self.get_object()
        
        if order.status == Order.Status.CANCELLED:
            return Response(
                {"detail": "Order is already cancelled."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not request.user.is_staff and order.status != Order.Status.PENDING:
            return Response(
                {"detail": "Only pending orders can be cancelled. Please contact the shop."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if order.status == Order.Status.DELIVERED:
            return Response(
                {"detail": "Delivered orders cannot be cancelled."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        reason = request.data.get("cancellation_reason", "")
        
        with transaction.atomic():
            for item in order.items.all():
                ProductVariant.objects.filter(id=item.variant_id).update(
                    stock_quantity=F("stock_quantity") + item.quantity
                )
            order.status = Order.Status.CANCELLED
            order.cancelled_at = timezone.now()
            order.cancellation_reason = reason
            order.save(update_fields=["status", "cancelled_at", "cancellation_reason", "updated_at"])

        return Response(OrderReadSerializer(order).data)
    
    @action(detail=True, methods=["patch"], permission_classes=[IsAdminUser])
    def update_status(self, request, pk=None):
        order = self.get_object()
        new_status = request.data.get("status")
        new_payment_status = request.data.get("payment_status")
        assigned_to_id = request.data.get("assigned_to")

        if new_status:
            if new_status not in Order.Status.values:
                return Response(
                    {"status": "Invalid order status."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if new_status == Order.Status.CANCELLED:
                return Response(
                    {"detail": "Use the /cancel/ endpoint to cancel and restore stock."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            order.status = new_status
            if new_status == Order.Status.DELIVERED and not order.delivered_at:
                order.delivered_at = timezone.now()

        if new_payment_status:
            if new_payment_status not in Order.PaymentStatus.values:
                return Response(
                    {"payment_status": "Invalid payment status."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            order.payment_status = new_payment_status

        if "assigned_to" in request.data:
            order.assigned_to_id = assigned_to_id

        order.save()
        return Response(OrderReadSerializer(order).data)