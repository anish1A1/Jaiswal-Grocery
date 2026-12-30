from django.shortcuts import render
from rest_framework.permissions import IsAdminUser
from rest_framework import viewsets, filters
from .models import Category, Product, ProductVariant

from .serializers import (
    CategorySerializer,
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
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    lookup_field = 'slug'
    
    def get_queryset(self):
        if self.request.user.is_authenticated and self.request.user.is_staff == True:
            return Category.objects.all()
        return super().get_queryset()