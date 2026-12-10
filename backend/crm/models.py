import uuid

from django.core.validators import RegexValidator
from django.db import models


phone_validator = RegexValidator(r"^\+[1-9][0-9]{7,14}$", "Use an international phone number.")


class Customer(models.Model):
    STATUS_CHOICES = [
        ("lead", "Lead"),
        ("prospect", "Prospect"),
        ("active", "Active"),
        ("inactive", "Inactive"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    store_customer = models.OneToOneField(
        "store.Customer",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="crm_profile",
    )
    full_name = models.CharField(max_length=120)
    phone_e164 = models.CharField(max_length=16, unique=True, validators=[phone_validator])
    email = models.EmailField(max_length=254, blank=True)
    company = models.CharField(max_length=160, blank=True)
    address = models.CharField(max_length=240, blank=True)
    city = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["full_name", "phone_e164"]

    def __str__(self):
        return f"{self.full_name} — {self.phone_e164}"


class Lead(models.Model):
    SOURCE_CHOICES = [
        ("website", "Website"),
        ("phone", "Phone"),
        ("social", "Social media"),
        ("referral", "Referral"),
        ("walk-in", "Walk-in"),
        ("campaign", "Campaign"),
        ("other", "Other"),
    ]
    STATUS_CHOICES = [
        ("new", "New"),
        ("contacted", "Contacted"),
        ("qualified", "Qualified"),
        ("converted", "Converted"),
        ("lost", "Lost"),
    ]

    name = models.CharField(max_length=120)
    phone_e164 = models.CharField(max_length=16, validators=[phone_validator])
    email = models.EmailField(max_length=254, blank=True)
    company = models.CharField(max_length=160, blank=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default="website")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="new")
    owner = models.ForeignKey(
        "auth.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="owned_crm_leads",
    )
    customer = models.OneToOneField(
        Customer,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="lead",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} — {self.get_status_display()}"


class Deal(models.Model):
    STAGE_CHOICES = [
        ("new", "New"),
        ("qualified", "Qualified"),
        ("proposal", "Proposal"),
        ("negotiation", "Negotiation"),
        ("won", "Won"),
        ("lost", "Lost"),
    ]

    title = models.CharField(max_length=200)
    customer = models.ForeignKey(
        Customer,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="deals",
    )
    lead = models.ForeignKey(
        Lead,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="deals",
    )
    amount_paisa = models.PositiveBigIntegerField(default=0)
    stage = models.CharField(max_length=20, choices=STAGE_CHOICES, default="new")
    probability = models.PositiveSmallIntegerField(default=0)
    expected_close = models.DateField(null=True, blank=True)
    owner = models.ForeignKey(
        "auth.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="owned_crm_deals",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(probability__lte=100),
                name="crm_deal_probability_lte_100",
            )
        ]

    def __str__(self):
        return f"{self.title} — {self.get_stage_display()}"


class Activity(models.Model):
    TYPE_CHOICES = [
        ("call", "Call"),
        ("email", "Email"),
        ("meeting", "Meeting"),
        ("task", "Task"),
        ("note", "Note"),
    ]

    subject = models.CharField(max_length=200)
    activity_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="task")
    customer = models.ForeignKey(Customer, null=True, blank=True, on_delete=models.SET_NULL, related_name="activities")
    lead = models.ForeignKey(Lead, null=True, blank=True, on_delete=models.SET_NULL, related_name="activities")
    deal = models.ForeignKey(Deal, null=True, blank=True, on_delete=models.SET_NULL, related_name="activities")
    assigned_to = models.ForeignKey(
        "auth.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_crm_activities",
    )
    due_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    outcome = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-due_at", "-created_at"]

    def __str__(self):
        return self.subject
