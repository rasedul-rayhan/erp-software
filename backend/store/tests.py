import json
import os
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from crm.models import Activity, Customer as CrmCustomer, Deal, Lead

from .models import (
    Customer,
    Order,
    OrderItem,
    Payment,
    Product,
    ProductVariant,
)


class OrderApiTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            id="linen-shirt-test",
            category="men",
            name="Linen Shirt",
            price_paisa=245000,
            offer_price_paisa=199000,
            image="images/p2.svg",
        )
        self.variant = ProductVariant.objects.create(
            product=self.product,
            color="black",
            size="M",
            stock=20,
        )
        self.payload = {
            "customerName": "Test Customer",
            "phone": "01712345678",
            "email": "test@example.com",
            "address": "1 Main Street",
            "city": "Dhaka",
            "district": "Dhaka",
            "paymentMethod": "cod",
            "items": [
                {
                    "productId": self.product.pk,
                    "color": "black",
                    "size": "M",
                    "quantity": 2,
                }
            ],
        }

    def post_order(self):
        return self.client.post(
            "/api/orders",
            data=json.dumps(self.payload),
            content_type="application/json",
        )

    def test_order_and_customer_details_are_saved_and_stock_is_decremented(self):
        response = self.post_order()

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["total"], 4060)
        self.assertTrue(Order.objects.filter(public_reference=body["reference"]).exists())
        self.assertEqual(Customer.objects.get().phone_e164, "+8801712345678")
        self.assertEqual(OrderItem.objects.get().quantity, 2)
        self.assertEqual(Payment.objects.get().amount_paisa, 406000)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 18)

    def test_insufficient_stock_does_not_create_an_order_or_change_stock(self):
        self.variant.stock = 1
        self.variant.save()

        response = self.post_order()

        self.assertEqual(response.status_code, 409)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(OrderItem.objects.count(), 0)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 1)

    def test_admin_cancellation_restores_inventory_and_reopening_checks_stock(self):
        response = self.post_order()
        order = Order.objects.get(public_reference=response.json()["reference"])
        admin_user = get_user_model().objects.create_superuser(
            username="inventory-admin",
            email="admin@example.test",
            password="test-only-password",
        )
        self.client.force_login(admin_user)
        change_url = f"/admin/store/order/{order.pk}/change/"

        change_page = self.client.get(change_url)
        inline = change_page.context["inline_admin_formsets"][0]
        formset = inline.formset
        inline_data = {
            formset.add_prefix(name): formset.management_form[name].value()
            for name in ("TOTAL_FORMS", "INITIAL_FORMS", "MIN_NUM_FORMS", "MAX_NUM_FORMS")
        }
        for form in formset.forms:
            for name, field in form.fields.items():
                if field.widget.is_hidden:
                    inline_data[form.add_prefix(name)] = form[name].value()

        response = self.client.post(
            change_url,
            {
                **inline_data,
                "status": "cancelled",
                "payment_status": "pending",
                "_save": "Save",
            },
        )

        self.assertEqual(response.status_code, 302)
        order.refresh_from_db()
        self.variant.refresh_from_db()
        self.assertEqual(order.status, "cancelled")
        self.assertEqual(self.variant.stock, 20)

        self.variant.stock = 1
        self.variant.save()
        response = self.client.post(
            change_url,
            {
                **inline_data,
                "status": "pending",
                "payment_status": "pending",
                "_save": "Save",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Not enough stock to reopen")
        order.refresh_from_db()
        self.variant.refresh_from_db()
        self.assertEqual(order.status, "cancelled")
        self.assertEqual(self.variant.stock, 1)


class CrmTests(TestCase):
    def test_agent_orders_are_paginated_and_dashboard_loads(self):
        Order.objects.bulk_create(
            [
                Order(
                    public_reference=f"MSN-{index:032X}",
                    customer_name=f"Customer {index}",
                    phone_e164="+8801712345678",
                    email=f"customer{index}@example.test",
                    address="1 Main Street",
                    city="Dhaka",
                    district="Dhaka",
                    payment_method="cod",
                    subtotal_paisa=100000,
                    delivery_fee_paisa=8000,
                    total_paisa=108000,
                )
                for index in range(51)
            ]
        )
        admin_user = get_user_model().objects.create_superuser(
            username="crm-pagination-admin",
            email="pagination@example.test",
            password="test-only-password",
        )
        self.client.force_login(admin_user)

        dashboard = self.client.get("/admin/agent-dashboard/")
        self.assertEqual(dashboard.status_code, 200)
        self.assertContains(dashboard, "Agent Dashboard")

        with CaptureQueriesContext(connection) as queries:
            first_page = self.client.get("/admin/agent-orders/")
        self.assertEqual(first_page.status_code, 200)
        self.assertContains(first_page, "Page 1 of 2")
        self.assertContains(first_page, "51 orders")
        self.assertLess(len(queries), 30)

        second_page = self.client.get("/admin/agent-orders/?page=2")
        self.assertEqual(second_page.status_code, 200)
        self.assertContains(second_page, "Page 2 of 2")

    def test_crm_records_and_dashboard_metrics_are_available(self):
        customer = CrmCustomer.objects.create(
            full_name="CRM Customer",
            phone_e164="+8801712345678",
            email="crm@example.test",
            status="active",
        )
        lead = Lead.objects.create(
            name="Qualified Lead",
            phone_e164="+8801712345679",
            source="referral",
            status="qualified",
        )
        deal = Deal.objects.create(
            title="Bulk order",
            customer=customer,
            lead=lead,
            amount_paisa=250000,
            stage="proposal",
            probability=60,
        )
        Activity.objects.create(
            subject="Call the lead",
            activity_type="call",
            lead=lead,
            deal=deal,
            due_at=timezone.now() - timedelta(days=1),
        )

        admin_user = get_user_model().objects.create_superuser(
            username="crm-admin",
            email="crm-admin@example.test",
            password="test-only-password",
        )
        self.client.force_login(admin_user)

        dashboard = self.client.get("/admin/")
        self.assertEqual(dashboard.status_code, 200)
        self.assertContains(dashboard, "Agent Dashboard")
        self.assertContains(dashboard, ">Orders</a>")
        self.assertContains(dashboard, "Open leads")
        self.assertContains(dashboard, "Open pipeline")
        self.assertContains(dashboard, "Overdue follow-ups")
        self.assertContains(dashboard, "৳2,500")

        for model_name in ("lead", "deal", "activity", "customer"):
            response = self.client.get(f"/admin/crm/{model_name}/")
            self.assertEqual(response.status_code, 200)

        order_page = self.client.get("/admin/agent-orders/")
        self.assertEqual(order_page.status_code, 200)
        self.assertContains(order_page, "Manage all orders")
        self.assertContains(order_page, "Good But No Response")
        self.assertContains(order_page, "Awaiting Stock")

        lead.status = "converted"
        lead.save()
        deal.stage = "won"
        deal.save()
        dashboard = self.client.get("/admin/")
        self.assertContains(dashboard, "৳0")


class CmsAdminTests(TestCase):
    def test_catalog_and_cms_content_are_served_from_database(self):
        catalog_response = self.client.get("/api/products")
        self.assertEqual(catalog_response.status_code, 200)
        products = catalog_response.json()
        featured = next(product for product in products if product["id"] == "leather-tote")
        self.assertTrue(featured["isFeatured"])
        self.assertEqual(
            next(variant for variant in featured["variants"] if variant["color"] == "black")["stock"],
            20,
        )

        homepage_response = self.client.get("/api/homepage-content")
        self.assertEqual(homepage_response.status_code, 200)
        homepage = homepage_response.json()
        self.assertEqual(homepage["banners"][0]["title"], "Timeless pieces, made for today.")
        self.assertIn("offers", [section["key"] for section in homepage["sections"]])

        for slug in (
            "about",
            "faq",
            "shipping-returns",
            "privacy",
            "terms",
            "size-guide",
            "contact",
            "account",
            "track-order",
        ):
            with self.subTest(page=slug):
                page_response = self.client.get(f"/api/pages/{slug}")
                self.assertEqual(page_response.status_code, 200)

    def test_bootstrap_admin_is_idempotent_and_can_access_admin(self):
        environment = {
            "DJANGO_ADMIN_USERNAME": "test-store-admin",
            "DJANGO_ADMIN_EMAIL": "admin@example.test",
            "DJANGO_ADMIN_PASSWORD": "test-only-password",
        }
        with patch.dict(os.environ, environment):
            call_command("bootstrap_admin", stdout=StringIO())
            call_command("bootstrap_admin", stdout=StringIO())

        self.assertTrue(
            self.client.login(
                username=environment["DJANGO_ADMIN_USERNAME"],
                password=environment["DJANGO_ADMIN_PASSWORD"],
            )
        )
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dashboard")
        self.assertContains(response, "/static/store/admin.css")
        self.assertNotContains(response, "Add a product")
        self.assertContains(response, "Add product")
        self.assertContains(response, "/admin/store/product/add/")
        self.assertContains(response, "Content Management")
        self.assertContains(response, "maison-sidebar-group")
        self.assertNotContains(response, "All management tools")

        content_management = self.client.get("/admin/store/")
        self.assertEqual(content_management.status_code, 200)
        self.assertContains(content_management, "Products")

        authorities = self.client.get("/admin/auth/")
        self.assertEqual(authorities.status_code, 200)
        self.assertContains(authorities, "Users")

    def test_dashboard_summarizes_orders_and_links_recent_order(self):
        order = Order.objects.create(
            public_reference="MSN-1234567890ABCDEF1234567890ABCDEF",
            customer_name="Dashboard Customer",
            phone_e164="+8801712345678",
            email="dashboard@example.test",
            address="1 Main Street",
            city="Dhaka",
            district="Dhaka",
            payment_method="cod",
            subtotal_paisa=100000,
            delivery_fee_paisa=8000,
            total_paisa=108000,
        )
        cancelled_order = Order.objects.create(
            public_reference="MSN-ABCDEF1234567890ABCDEF1234567890",
            customer_name="Cancelled Customer",
            phone_e164="+8801712345679",
            email="cancelled@example.test",
            address="2 Main Street",
            city="Dhaka",
            district="Dhaka",
            status="cancelled",
            payment_method="cod",
            subtotal_paisa=500000,
            delivery_fee_paisa=8000,
            total_paisa=508000,
        )
        Order.objects.filter(pk=cancelled_order.pk).update(
            created_at=timezone.now() - timedelta(days=1)
        )
        admin_user = get_user_model().objects.create_superuser(
            username="dashboard-admin",
            email="admin@example.test",
            password="test-only-password",
        )
        self.client.force_login(admin_user)

        response = self.client.get("/admin/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sales value")
        self.assertContains(response, "৳1,080")
        self.assertContains(response, "Total orders")
        self.assertContains(response, "Pending orders")
        self.assertContains(response, order.public_reference)
        self.assertContains(response, f"/admin/store/order/{order.pk}/change/")

        today = timezone.localdate().isoformat()
        response = self.client.get(
            "/admin/",
            {"start_date": today, "end_date": today},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Daily orders &amp; sales")
        self.assertContains(response, order.public_reference)
        self.assertNotContains(response, cancelled_order.public_reference)
        self.assertContains(response, "৳1,080")
