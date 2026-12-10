from django import forms
from django.contrib import admin, messages
from django.db import transaction
from django.db.models import F
from django.http import HttpResponseRedirect
from django.utils.html import format_html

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


def adjust_order_inventory(order, old_status, new_status, *, lock=False):
    if old_status == new_status or (
        (old_status == "cancelled") == (new_status == "cancelled")
    ):
        return None

    requirements = {}
    for product_id, color, size, quantity in order.items.values_list(
        "product_id",
        "color",
        "size",
        "quantity",
    ):
        key = (product_id, color, size)
        requirements[key] = requirements.get(key, 0) + quantity

    direction = -1 if old_status == "cancelled" else 1
    variants = []
    for (product_id, color, size), quantity in sorted(requirements.items()):
        queryset = ProductVariant.objects.filter(
            product_id=product_id,
            color=color,
            size=size,
        )
        if lock:
            queryset = queryset.select_for_update()
        variant = queryset.first()
        if variant is None:
            return "A product variant in this order no longer exists."
        if direction < 0 and variant.stock < quantity:
            return f"Not enough stock to reopen this order's {variant}."
        variants.append((variant, quantity))

    if lock:
        for variant, quantity in variants:
            ProductVariant.objects.filter(pk=variant.pk).update(
                stock=F("stock") + direction * quantity
            )
    return None


class OrderAdminForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        instance = kwargs.get("instance")
        self.original_status = instance.status if instance and instance.pk else None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        new_status = cleaned_data.get("status")
        old_status = self.original_status
        if (
            self.instance.pk
            and new_status
            and old_status
            and (old_status == "cancelled") != (new_status == "cancelled")
        ):
            error = adjust_order_inventory(self.instance, old_status, new_status)
            if error:
                self.add_error("status", error)
        return cleaned_data


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    fields = ("color", "size", "stock", "image_file")
    extra = 1
    verbose_name = "product variant"
    verbose_name_plural = "variants, stock, and images"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "price_paisa",
        "offer_price_paisa",
        "is_featured",
        "is_active",
    )
    list_filter = ("category", "is_featured", "is_active")
    list_editable = ("is_featured", "is_active")
    search_fields = ("id", "name")
    inlines = (ProductVariantInline,)
    fieldsets = (
        (
            None,
            {
                "fields": ("id", "name", "category", "description", "is_active", "is_featured"),
                "description": "Enter product details. Keep the product ID unchanged after creating the product.",
            },
        ),
        (
            "Pricing (paisa; ৳1 = 100 paisa)",
            {
                "fields": ("price_paisa", "offer_price_paisa"),
                "description": "Enter the regular price. Leave the offer price blank when there is no discount.",
            },
        ),
        (
            "Product image",
            {
                "fields": ("image_file", "image"),
                "description": "Upload an image or enter a website path/URL instead.",
            },
        ),
    )

    def get_readonly_fields(self, request, obj=None):
        return ("id",) if obj else ()


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("phone_e164", "role", "created_at")
    list_filter = ("role",)
    search_fields = ("phone_e164",)
    readonly_fields = ("id", "phone_e164", "role", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False




class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    fields = (
        "product_name",
        "color",
        "size",
        "unit_price_paisa",
        "quantity",
        "line_total_paisa",
    )
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    form = OrderAdminForm
    list_per_page = 50
    show_full_result_count = False
    list_display = (
        "public_reference",
        "customer_name",
        "phone_e164",
        "total_paisa",
        "status",
        "payment_status",
        "created_at",
        "assigned_agent",
        "customer_phone",
    )
    list_filter = ("status", "payment_status", "payment_method", "created_at")
    search_fields = ("public_reference", "customer_name", "phone_e164", "email")
    readonly_fields = (
        "id",
        "public_reference",
        "customer",
        "customer_name",
        "phone_e164",
        "email",
        "address",
        "city",
        "district",
        "payment_method",
        "subtotal_paisa",
        "delivery_fee_paisa",
        "total_paisa",
        "created_at",
        "updated_at",
        "assigned_agent",
        "customer_phone",
    )
    inlines = (OrderItemInline,)
    fieldsets = (
        (
            "Order",
            {
                "fields": (
                    "id",
                    "public_reference",
                    "status",
                    "assigned_agent",
                    "agent_notes",
                    "created_at",
                    "updated_at",
                )
            },
        ),
        (
            "Customer and delivery",
            {
                "fields": (
                    "customer",
                    "customer_name",
                    "phone_e164",
                    "customer_phone",
                    "email",
                    "address",
                    "city",
                    "district",
                )
            },
        ),
        (
            "Payment and totals (paisa; ৳1 = 100 paisa)",
            {
                "fields": (
                    "payment_method",
                    "payment_status",
                    "subtotal_paisa",
                    "delivery_fee_paisa",
                    "total_paisa",
                )
            },
        ),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("assigned_agent", "customer")

    @admin.display(description="Call customer")
    def customer_phone(self, obj):
        return format_html('<a href="tel:{}">{}</a>', obj.phone_e164, obj.phone_e164)

    def save_model(self, request, obj, form, change):
        with transaction.atomic():
            if obj.assigned_agent_id is None:
                obj.assigned_agent = request.user
            if change:
                old_status = Order.objects.select_for_update().get(pk=obj.pk).status
                error = adjust_order_inventory(
                    obj,
                    old_status,
                    obj.status,
                    lock=True,
                )
                if error:
                    obj.status = old_status
                    request.order_inventory_error = error
            super().save_model(request, obj, form, change)

    def response_change(self, request, obj):
        error = getattr(request, "order_inventory_error", None)
        if error:
            self.message_user(
                request,
                f"The order status was not changed: {error}",
                level=messages.ERROR,
            )
            return HttpResponseRedirect(request.path)
        return super().response_change(request, obj)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("order", "gateway", "status", "amount_paisa", "created_at")
    list_filter = ("gateway", "status", "created_at")
    search_fields = ("order__public_reference", "gateway_transaction_id")
    readonly_fields = tuple(field.name for field in Payment._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(HomepageBanner)
class HomepageBannerAdmin(admin.ModelAdmin):
    list_display = ("title", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")
    list_filter = ("is_active",)
    search_fields = ("title", "eyebrow")
    fieldsets = (
        (None, {"fields": ("eyebrow", "title", "description")}),
        ("Banner image", {"fields": ("image_url", "image_file")}),
        ("Call to action", {"fields": ("link_text", "link_url")}),
        ("Display", {"fields": ("is_active", "sort_order")}),
    )


@admin.register(HomepageSection)
class HomepageSectionAdmin(admin.ModelAdmin):
    list_display = ("heading", "key", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")
    list_filter = ("is_active",)
    search_fields = ("heading", "key")


@admin.register(SitePage)
class SitePageAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "is_published", "updated_at")
    list_editable = ("is_published",)
    list_filter = ("is_published",)
    search_fields = ("title", "slug", "body")
    prepopulated_fields = {"slug": ("title",)}
    fieldsets = (
        (None, {"fields": ("slug", "eyebrow", "title", "lead", "is_published")}),
        ("Page content", {"fields": ("body",)}),
    )
    readonly_fields = ("updated_at",)


admin.site.site_header = "MAISON Content Management"
admin.site.site_title = "MAISON CMS"
admin.site.index_title = "Content management"
