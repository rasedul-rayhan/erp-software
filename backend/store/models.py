import uuid

from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError
from django.db import models


phone_validator = RegexValidator(r"^\+[1-9][0-9]{7,14}$", "Use an international phone number.")


def validate_image_size(image):
    if image.size > 5 * 1024 * 1024:
        raise ValidationError("Image uploads must be 5 MB or smaller.")


class Product(models.Model):
    CATEGORY_CHOICES = [
        ("women", "Women"),
        ("men", "Men"),
        ("accessories", "Accessories"),
        ("gifts", "Gifts"),
    ]

    id = models.CharField(max_length=100, primary_key=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price_paisa = models.PositiveBigIntegerField()
    offer_price_paisa = models.PositiveBigIntegerField(null=True, blank=True)
    image = models.CharField(max_length=255, blank=True)
    image_file = models.ImageField(
        upload_to="products/",
        null=True,
        blank=True,
        validators=[validate_image_size],
    )
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def clean(self):
        if not self.image and not self.image_file:
            raise ValidationError(
                {"image_file": "Upload a product image or provide an image URL/path."}
            )
        if (
            self.offer_price_paisa is not None
            and (self.offer_price_paisa <= 0 or self.offer_price_paisa >= self.price_paisa)
        ):
            raise ValidationError(
                {"offer_price_paisa": "Enter an offer price greater than zero and below the regular price."}
            )

    def __str__(self):
        return self.name


class ProductVariant(models.Model):
    COLOR_CHOICES = [
        ("original", "Original"),
        ("black", "Black"),
        ("white", "White"),
        ("green", "Green"),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants")
    color = models.CharField(max_length=20, choices=COLOR_CHOICES)
    size = models.CharField(max_length=20)
    stock = models.PositiveIntegerField(default=0)
    image_file = models.ImageField(
        upload_to="variants/",
        null=True,
        blank=True,
        validators=[validate_image_size],
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["product", "color", "size"],
                name="unique_product_variant",
            )
        ]

    def __str__(self):
        return f"{self.product.name} — {self.color} / {self.size}"


class Customer(models.Model):
    ROLE_CHOICES = [("customer", "Customer"), ("admin", "Admin")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone_e164 = models.CharField(max_length=16, unique=True, validators=[phone_validator])
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="customer")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.phone_e164} ({self.role})"




class Order(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("incomplete", "Incomplete"),
        ("good_no_response", "Good But No Response"),
        ("no_response", "No Response"),
        ("follow_up", "Follow Up"),
        ("advance_payment", "Advance Payment"),
        ("advance_required", "Advance Required"),
        ("hold", "Hold"),
        ("awaiting_stock", "Awaiting Stock"),
        ("pre_order", "Pre Order"),
        ("confirmed", "Confirmed"),
        ("processing", "Processing"),
        ("shipped", "Shipped"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]
    PAYMENT_STATUS_CHOICES = [
        ("pending", "Pending"),
        ("paid", "Paid"),
        ("failed", "Failed"),
        ("refunded", "Refunded"),
    ]
    PAYMENT_METHOD_CHOICES = [
        ("cod", "Cash on delivery"),
        ("sslcommerz", "SSLCommerz"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    public_reference = models.CharField(max_length=40, unique=True)
    customer = models.ForeignKey(
        Customer,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="orders",
    )
    customer_name = models.CharField(max_length=120)
    phone_e164 = models.CharField(max_length=16, validators=[phone_validator])
    email = models.EmailField(max_length=254)
    address = models.CharField(max_length=240)
    city = models.CharField(max_length=100)
    district = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    assigned_agent = models.ForeignKey(
        "auth.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_orders",
    )
    agent_notes = models.TextField(blank=True)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default="pending",
    )
    subtotal_paisa = models.PositiveBigIntegerField()
    delivery_fee_paisa = models.PositiveBigIntegerField()
    total_paisa = models.PositiveBigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["status", "-created_at"],
                name="order_status_created_idx",
            ),
        ]

    @property
    def total_taka(self):
        return f"{self.total_paisa // 100:,}"

    def __str__(self):
        return self.public_reference


class OrderItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    color = models.CharField(max_length=20)
    size = models.CharField(max_length=20)
    product_name = models.CharField(max_length=200)
    unit_price_paisa = models.PositiveBigIntegerField()
    quantity = models.PositiveSmallIntegerField()
    line_total_paisa = models.PositiveBigIntegerField()

    def __str__(self):
        return f"{self.product_name} × {self.quantity}"


class Payment(models.Model):
    GATEWAY_CHOICES = [("cod", "Cash on delivery"), ("sslcommerz", "SSLCommerz")]
    STATUS_CHOICES = [
        ("initiated", "Initiated"),
        ("pending", "Pending"),
        ("paid", "Paid"),
        ("failed", "Failed"),
        ("refunded", "Refunded"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
    gateway = models.CharField(max_length=20, choices=GATEWAY_CHOICES)
    gateway_transaction_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    amount_paisa = models.PositiveBigIntegerField()
    gateway_payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.order.public_reference} — {self.gateway}"


class HomepageBanner(models.Model):
    eyebrow = models.CharField(max_length=120, blank=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    image_url = models.CharField(max_length=255, blank=True)
    image_file = models.ImageField(
        upload_to="banners/",
        null=True,
        blank=True,
        validators=[validate_image_size],
    )
    link_text = models.CharField(max_length=80, blank=True)
    link_url = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "homepage banner"
        verbose_name_plural = "homepage banners"

    def __str__(self):
        return self.title


class HomepageSection(models.Model):
    key = models.SlugField(max_length=50, unique=True)
    heading = models.CharField(max_length=160)
    subheading = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.heading


class SitePage(models.Model):
    slug = models.SlugField(max_length=100, unique=True)
    eyebrow = models.CharField(max_length=120, blank=True)
    title = models.CharField(max_length=200)
    lead = models.CharField(max_length=300, blank=True)
    body = models.TextField(blank=True, help_text="Use a blank line to separate paragraphs.")
    is_published = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["slug"]

    def __str__(self):
        return self.title
