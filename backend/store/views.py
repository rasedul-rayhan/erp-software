import json
import logging
import re
import uuid

from django.conf import settings
from django.db import DatabaseError, transaction
from django.db.models import F
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import (
    Customer,
    HomepageBanner,
    HomepageSection,
    Order,
    OrderItem,
    Payment,
    Product,
    ProductVariant,
    SitePage,
)


logger = logging.getLogger(__name__)
PHONE_PATTERN = re.compile(r"^\+[1-9][0-9]{7,14}$")


class RequestError(Exception):
    def __init__(self, message, status=400):
        self.message = message
        self.status = status


def api_error(message, status):
    return JsonResponse({"error": "request_error", "message": message}, status=status)


def normalize_phone(value):
    if not isinstance(value, str):
        return None
    trimmed = value.strip()
    if re.search(r"[^0-9+\s().-]", trimmed) or "+" in trimmed[1:]:
        return None
    digits = re.sub(r"[^0-9]", "", trimmed)
    if trimmed.startswith("+"):
        normalized = f"+{digits}"
    elif len(digits) == 11 and digits.startswith("01"):
        normalized = f"+880{digits[1:]}"
    elif len(digits) == 13 and digits.startswith("8801"):
        normalized = f"+{digits}"
    else:
        return None
    return normalized if PHONE_PATTERN.fullmatch(normalized) else None


def clean_text(value, name, minimum, maximum):
    if not isinstance(value, str):
        raise RequestError(f"Enter a valid {name}.")
    value = value.strip()
    if not minimum <= len(value) <= maximum or any(ord(char) < 32 for char in value):
        raise RequestError(f"Enter a valid {name}.")
    return value


def money(paisa):
    return paisa / 100


def serialize_product(product):
    image = product.image_file.url if product.image_file else product.image
    return {
        "id": product.pk,
        "category": product.category,
        "name": product.name,
        "description": product.description,
        "price": money(product.price_paisa),
        "offerPrice": (
            money(product.offer_price_paisa)
            if product.offer_price_paisa is not None
            else None
        ),
        "image": image,
        "isFeatured": product.is_featured,
        "variants": [
            {
                "color": variant.color,
                "size": variant.size,
                "stock": variant.stock,
                "image": variant.image_file.url if variant.image_file else None,
            }
            for variant in product.variants.all()
        ],
    }


def serialize_banner(banner):
    return {
        "eyebrow": banner.eyebrow,
        "title": banner.title,
        "description": banner.description,
        "image": banner.image_file.url if banner.image_file else banner.image_url,
        "linkText": banner.link_text,
        "linkUrl": banner.link_url,
    }


@require_GET
def health_check(request):
    try:
        Product.objects.exists()
    except DatabaseError:
        logger.exception("Database health check failed")
        return JsonResponse({"status": "error", "database": "unavailable"}, status=503)
    return JsonResponse({"status": "ok", "database": "connected"})


@require_GET
def list_products(request):
    return JsonResponse(
        [
            serialize_product(product)
            for product in Product.objects.filter(is_active=True).prefetch_related("variants")
        ],
        safe=False,
    )


@require_GET
def list_offers(request):
    products = Product.objects.filter(
        is_active=True,
        offer_price_paisa__isnull=False,
    ).prefetch_related("variants")
    return JsonResponse([serialize_product(product) for product in products], safe=False)


@require_GET
def homepage_content(request):
    return JsonResponse(
        {
            "banners": [
                serialize_banner(banner)
                for banner in HomepageBanner.objects.filter(is_active=True)
            ],
            "sections": list(
                HomepageSection.objects.all().values(
                    "key",
                    "heading",
                    "subheading",
                    "is_active",
                )
            ),
        }
    )


@require_GET
def site_page(request, slug):
    page = SitePage.objects.filter(slug=slug, is_published=True).first()
    if page is None:
        return api_error("Page not found.", 404)
    return JsonResponse(
        {
            "slug": page.slug,
            "eyebrow": page.eyebrow,
            "title": page.title,
            "lead": page.lead,
            "body": page.body,
        }
    )


@csrf_exempt
@require_POST
def create_order(request):
    if request.content_type != "application/json":
        return api_error("Send order details as JSON.", 415)
    try:
        payload = json.loads(request.body)
        if not isinstance(payload, dict):
            raise RequestError("Invalid order details.")
        name = clean_text(payload.get("customerName"), "name", 2, 120)
        phone = normalize_phone(payload.get("phone"))
        if not phone:
            raise RequestError("Enter a valid Bangladesh or international phone number.")
        email = clean_text(payload.get("email"), "email", 3, 254)
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise RequestError("Enter a valid email address.")
        address = clean_text(payload.get("address"), "delivery address", 5, 240)
        city = clean_text(payload.get("city"), "city", 2, 100)
        district = clean_text(payload.get("district"), "district", 2, 100)
        if payload.get("paymentMethod") != "cod":
            raise RequestError("Only cash on delivery is available.", 400)
        items = payload.get("items")
        if not isinstance(items, list) or not 1 <= len(items) <= 50:
            raise RequestError("An order must contain between 1 and 50 items.")

        validated_items = []
        for item in items:
            if not isinstance(item, dict):
                raise RequestError("Invalid product in order.")
            product_id = clean_text(item.get("productId"), "product", 1, 100)
            color = clean_text(item.get("color"), "color", 1, 20)
            size = clean_text(item.get("size"), "size", 1, 20)
            quantity = item.get("quantity")
            if isinstance(quantity, bool) or not isinstance(quantity, int) or not 1 <= quantity <= 99:
                raise RequestError("Each item quantity must be between 1 and 99.")
            validated_items.append((product_id, color, size, quantity))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return api_error("Invalid JSON order details.", 400)
    except RequestError as error:
        return api_error(error.message, error.status)

    try:
        with transaction.atomic():
            lines = []
            subtotal = 0
            for product_id, color, size, quantity in validated_items:
                variant = (
                    ProductVariant.objects.select_for_update()
                    .select_related("product")
                    .filter(
                        product_id=product_id,
                        color=color,
                        size=size,
                        product__is_active=True,
                    )
                    .first()
                )
                if variant is None:
                    raise RequestError("A selected product or variant is unavailable.")
                if variant.stock < quantity:
                    raise RequestError(
                        "A selected product does not have enough stock.",
                        409,
                    )
                price = variant.product.offer_price_paisa or variant.product.price_paisa
                subtotal += price * quantity
                ProductVariant.objects.filter(pk=variant.pk).update(
                    stock=F("stock") - quantity,
                    updated_at=timezone.now(),
                )
                lines.append((variant.product, color, size, price, quantity))

            customer, _ = Customer.objects.get_or_create(phone_e164=phone)
            delivery_fee = int(getattr(settings, "DELIVERY_FEE_PAISA", 8000))
            if delivery_fee < 0:
                raise RuntimeError("DELIVERY_FEE_PAISA must be non-negative")
            order_id = uuid.uuid4()
            reference = f"MSN-{order_id.hex.upper()}"
            order = Order.objects.create(
                id=order_id,
                public_reference=reference,
                customer=customer,
                customer_name=name,
                phone_e164=phone,
                email=email,
                address=address,
                city=city,
                district=district,
                payment_method="cod",
                subtotal_paisa=subtotal,
                delivery_fee_paisa=delivery_fee,
                total_paisa=subtotal + delivery_fee,
            )
            for product, color, size, price, quantity in lines:
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    color=color,
                    size=size,
                    product_name=product.name,
                    unit_price_paisa=price,
                    quantity=quantity,
                    line_total_paisa=price * quantity,
                )
            Payment.objects.create(
                order=order,
                gateway="cod",
                status="pending",
                amount_paisa=order.total_paisa,
            )
    except RequestError as error:
        return api_error(error.message, error.status)
    except DatabaseError:
        logger.exception("Could not save order")
        return api_error("The order could not be saved. Please try again.", 500)
    except Exception:
        logger.exception("Unexpected error while creating order")
        return api_error("The order could not be saved. Please try again.", 500)

    return JsonResponse(
        {
            "reference": order.public_reference,
            "status": order.status,
            "paymentStatus": order.payment_status,
            "subtotal": money(order.subtotal_paisa),
            "deliveryFee": money(order.delivery_fee_paisa),
            "total": money(order.total_paisa),
            "paymentMethod": order.payment_method,
        },
        status=201,
    )


@require_GET
def lookup_order(request, reference):
    reference = reference.upper()
    if not re.fullmatch(r"MSN-[A-F0-9]{32}", reference):
        return api_error("Order not found.", 404)
    order = Order.objects.filter(public_reference=reference).first()
    if order is None:
        return api_error("Order not found.", 404)
    return JsonResponse(
        {
            "reference": order.public_reference,
            "status": order.status,
            "paymentStatus": order.payment_status,
            "total": money(order.total_paisa),
            "createdAt": order.created_at.isoformat(),
        }
    )
