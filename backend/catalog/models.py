import uuid
from django.db import models
from django.db.models import Q, F
from django.utils.text import slugify

# We will generate a unique slug for each models that needs it
def generate_unique_slug(model_class, text):
    base_slug = slugify(text)
    slug = base_slug
    while model_class.objects.filter(slug=slug).exists():  #if same slug gets repeated rewrite the current
        slug = f"{base_slug}-{uuid.uuid4().hex[:6]}"
    return slug

class Category(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    image = models.ImageField(upload_to="categories/", null=True, blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Categories'    #This sets the human-readable plural name for our model
        ordering= ["display_order", "name"]
        
    # overriding our save method to generate and add slug in slug field
    def save(self, *args, **kwargs):    
        if not self.slug:
            self.slug = generate_unique_slug(Category, self.name)
        super().save(*args, **kwargs)
        
    def __str__(self):
        return self.name
    
class Product(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="products"
    )
    name = models.CharField(max_length=200)
    brand = models.CharField(max_length=100, blank=True)
    slug = models.SlugField(max_length=240, unique=True, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="products/", null=True, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [     # indexing our Product with the below fields, done for fast search/ lookups
            models.Index(fields=["category", "is_active"])
        ]
    
    def save(self, *args, **kwargs):
        if not self.slug:
            label = f"{self.brand} {self.name}".strip()
            self.slug = generate_unique_slug(Product, label)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.brand} {self.name}".strip()
    
class ProductVarient(models.Model):
    class UnitType(models.TextChoices):
        KG = "kg", "Kilogram (kg)"
        GRAM = "g", "Gram (g)"
        LITER = "L", "Liter (L)"
        ML = "ml", "Milliliter (ml)"
        PIECE = "pc", "Piece (pc)"
        PACKET = "pkt", "Packet (pkt)"
        DOZEN = "dz", "Dozen (dz)"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="variants"
    )
    sku = models.CharField(max_length=64, unique=True, null=True, blank=True)
    # sku e.g: ASH-ATTA-1KG, 5 kg pack: ASH-ATTA-5KG   for Aashirvaad Whole Wheat Atta. helps to track track inventory, sales, and orders.
    # Pack Size (e.g., 500 g, 1 kg, 1 pc)
    unit_value = models.DecimalField(max_digits=8, decimal_places=2, default=1)
    unit_type = models.CharField(
        max_length=10, choices=UnitType.choices, default=UnitType.PIECE
    )

    # Pricing & Stock (each pack size has its own price and stock)
    mrp = models.DecimalField(max_digits=10, decimal_places=2)
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    stock_quantity = models.PositiveIntegerField(default=0)
    is_default = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering=["selling_price"]
        
        constraints = [
            # Constraints enforces database level (e.g sqlLite, Postgress) integrity 
            # UniqueConstraints Ensures that a single field or a combination of fields is unique across the table (the modern replacement for unique_together). 
            
            models.UniqueConstraint(
                fields=["product", "unit_value", "unit_type"],
                name='unique_product_pack_size',
            ),
            
            # Constraint to check value
            # Selling price must be less then or equal to mrp
            models.CheckConstraint(
                condition=Q(selling_price__lte=F("mrp")),
                name="selling_price_lte_mrp",
            )  
        ]
        
    @property
    def pack_label(self):
        return f"{self.unit_value:g} {self.unit_type}"

    @property
    def in_stock(self):
        return self.is_active and self.stock_quantity > 0

    def __str__(self):
        return f"{self.product.name} - {self.pack_label}"
    
# We keep a main image field on Product for fast storefront grids and add a separate ProductImage model linked to Product
class ProductImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="images"
    )
    image = models.ImageField(upload_to="products/gallery/")
    alt_text = models.CharField(max_length=150, blank=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["display_order", "created_at"]

    def __str__(self):
        return f"Image for {self.product.name} (#{self.display_order})"
