from django.shortcuts import render
from rest_framework.permissions import IsAdminUser
from rest_framework import viewsets, filters
from django_filters.rest_framework import DjangoFilterBackend # type: ignore
from .models import Category, Product, ProductImage, ProductVarient
from django.db.models import Prefetch
from .serializers import (
    CategorySerializer,
    ProductImageSerializer,
    ProductSerializer,
    ProductVariantSerializer,
)
# Create your views here.


# We can also write this in permission.py and import it.
class IsAdminOrReadOnly(IsAdminUser):
    def has_permission(self, request, view):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        return super().has_permission(request, view)

# ModelViewSet provides us GenericViewSet + All 5 CRUD operations
class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    lookup_field = 'slug'   #needed for GET /categories/{slug}/   and also for put, patch and delete
    # default is id (pk).  but With lookup_field = "slug"  results: /api/categories/rice-and-grains/
    
    def get_queryset(self):
        if self.request.user.is_authenticated and self.request.user.is_staff == True:
            return Category.objects.all()
        return Category.objects.filter(is_active=True)
    
class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["category__slug", "brand"]
    search_fields = ["name", "brand", "description", "variants__sku"]
    ordering_fields = ["created_at", "name"]

    def get_queryset(self):
        active_variants = ProductVarient.objects.filter(is_active=True)
        return (
            Product.objects.select_related("category")
            .prefetch_related(
                Prefetch("variants", queryset=active_variants),
                "images",
            )
            .filter(is_active=True)
            .distinct()
        )
  

class ProductVarientViewSet(viewsets.ModelViewSet):
    queryset = ProductVarient.objects.select_related("product").filter(is_active=True)
    serializer_class = ProductVariantSerializer
    permission_classes = [IsAdminOrReadOnly]

class ProductImageViewSet(viewsets.ModelViewSet):
    queryset = ProductImage.objects.select_related("product").all()
    serializer_class = ProductImageSerializer
    permission_classes = [IsAdminOrReadOnly]