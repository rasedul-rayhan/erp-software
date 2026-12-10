from django.contrib import admin
from .models import Activity, Customer, Deal, Lead


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone_e164", "email", "status", "company", "updated_at")
    list_filter = ("status",)
    search_fields = ("full_name", "phone_e164", "email", "company", "address")
    readonly_fields = ("id", "created_at", "updated_at")
    autocomplete_fields = ("store_customer",)
    fieldsets = (
        ("Customer", {"fields": ("id", "full_name", "phone_e164", "email", "company")}),
        ("Profile", {"fields": ("status", "address", "city", "store_customer", "notes")}),
        ("History", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("name", "phone_e164", "source", "status", "owner", "created_at")
    list_filter = ("status", "source", "owner", "created_at")
    search_fields = ("name", "phone_e164", "email", "company")
    list_editable = ("status",)
    autocomplete_fields = ("owner", "customer")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Lead", {"fields": ("name", "phone_e164", "email", "company")}),
        ("CRM", {"fields": ("source", "status", "owner", "customer", "notes")}),
        ("History", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    list_display = ("title", "amount_paisa", "stage", "probability", "expected_close", "owner")
    list_filter = ("stage", "owner", "expected_close")
    search_fields = ("title", "customer__full_name", "customer__phone_e164", "lead__name")
    list_editable = ("stage",)
    autocomplete_fields = ("customer", "lead", "owner")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Deal", {"fields": ("title", "customer", "lead", "owner")}),
        ("Pipeline", {"fields": ("amount_paisa", "stage", "probability", "expected_close")}),
        ("Notes", {"fields": ("notes",)}),
        ("History", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ("subject", "activity_type", "assigned_to", "due_at", "completed_at")
    list_filter = ("activity_type", "assigned_to", "completed_at", "due_at")
    search_fields = ("subject", "outcome", "customer__full_name", "lead__name", "deal__title")
    autocomplete_fields = ("customer", "lead", "deal", "assigned_to")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Activity", {"fields": ("subject", "activity_type", "assigned_to")}),
        ("Related records", {"fields": ("customer", "lead", "deal")}),
        ("Schedule", {"fields": ("due_at", "completed_at")}),
        ("Notes", {"fields": ("outcome",)}),
        ("History", {"fields": ("created_at", "updated_at")}),
    )
