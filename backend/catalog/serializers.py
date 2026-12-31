from rest_framework import serializers
from .models import Category, Product, ProductVarient, ProductImage


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "image", "display_order", "is_active"]
        read_only_fields = ["id", "slug"]
        
        
class ProductVariantSerializer(serializers.ModelSerializer):
    pack_label = serializers.CharField(read_only=True)
    in_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = ProductVarient
        fields = [
            "id",
            "product",
            "sku",
            "unit_value",
            "unit_type",
            "pack_label",
            "mrp",
            "selling_price",
            "stock_quantity",
            "is_default",
            "is_active",
            "in_stock",
        ]
        read_only_fields = ["id"]
        
    def validate(self, attrs):
        
        # if mrp is given then the first parater "mrp" will be selected else, self.instance (of database) "mrp" is selected and if there none then it will be set to None.
        mrp = attrs.get("mrp", self.get_attribute(self.instance, "mrp", None))
        selling_price = attrs.get("selling_price", self.get_attribute(self.instance, "selling_price", None))
        
        if mrp is not None and selling_price is not None and selling_price > mrp:
            raise serializers.ValidationError(
                {"selling_price": "Selling price cannot be higher than MRP."}
            )
        return attrs

class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "product", "image", "alt_text", "display_order"]
        read_only_fields = ["id"]
        
class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    class Meta:
        model = Product
        fields = [
            "id",
            "category",
            "category_name",
            "name",
            "brand",
            "slug",
            "description",
            "image",        # primary image of product
            "images",       #secondary image (extra images)
            "is_active",
            "variants",
            "created_at",
        ]
        read_only_fields = ["id", "slug", "created_at"]


