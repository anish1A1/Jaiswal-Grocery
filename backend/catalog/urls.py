from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CategoryViewSet, ProductImageViewSet, ProductViewSet, ProductVarientViewSet


# since we used viewset the best approach will be to use router
router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("products", ProductViewSet, basename="product")
router.register("variants", ProductVarientViewSet, basename="variant")
router.register("images", ProductImageViewSet, basename="product-image")

urlpatterns = [
    path("", include(router.urls))    
]
