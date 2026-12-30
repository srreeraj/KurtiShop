from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from orders.models import Order, OrderItem, ReturnRequest
from products.models import Category, Color, Product, ProductVariant, Size


class DashboardOverviewTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_user(
            username="dashboard-admin",
            password="test-password",
            is_staff=True,
        )
        self.category = Category.objects.create(name="Dashboard Category")
        self.size = Size.objects.create(name="M")
        self.color = Color.objects.create(name="Navy")
        self.product = Product.objects.create(
            category=self.category,
            name="Dashboard Kurti",
        )
        self.variant = ProductVariant.objects.create(
            product=self.product,
            size=self.size,
            color=self.color,
            price=Decimal("100.00"),
            stock=3,
        )
        self.client.force_login(self.admin)

    def create_order(
        self,
        order_number,
        grand_total,
        payment_status=Order.PaymentStatus.PAID,
        order_status=Order.OrderStatus.CONFIRMED,
        created_at=None,
    ):
        order = Order.objects.create(
            order_number=order_number,
            guest_session_key=f"session-{order_number}",
            full_name="Dashboard Customer",
            email=f"{order_number.lower()}@example.com",
            phone="9999999999",
            address_line_1="1 Test Road",
            city="Kannur",
            state="Kerala",
            postal_code="670001",
            payment_status=payment_status,
            order_status=order_status,
            subtotal=grand_total,
            grand_total=grand_total,
        )
        if created_at:
            order.created_at = created_at
            order.save(update_fields=["created_at"])
        return order

    def create_order_item(self, order, quantity=2, total_price=Decimal("160.00")):
        return OrderItem.objects.create(
            order=order,
            variant=self.variant,
            product_name=self.product.name,
            variant_sku=self.variant.variant_sku,
            size=self.size.name,
            color=self.color.name,
            original_unit_price=Decimal("100.00"),
            unit_price=Decimal("80.00"),
            discount_percentage=20,
            quantity=quantity,
            total_price=total_price,
        )

    def test_sales_kpis_include_only_paid_non_cancelled_orders_in_period(self):
        paid_order = self.create_order("ORD-PAID01", Decimal("200.00"))
        paid_order.created_at = timezone.now().replace(hour=12, minute=0, second=0)
        paid_order.save(update_fields=["created_at"])
        cancelled_order = self.create_order(
            "ORD-CANCEL1",
            Decimal("500.00"),
            order_status=Order.OrderStatus.CANCELLED,
        )
        self.create_order_item(paid_order)
        self.create_order_item(cancelled_order, quantity=5, total_price=Decimal("500.00"))
        self.create_order(
            "ORD-REFUND1",
            Decimal("300.00"),
            payment_status=Order.PaymentStatus.REFUNDED,
        )
        self.create_order(
            "ORD-PENDING1",
            Decimal("400.00"),
            payment_status=Order.PaymentStatus.PENDING,
        )
        self.create_order(
            "ORD-OLD0001",
            Decimal("600.00"),
            created_at=timezone.now() - timedelta(days=40),
        )

        response = self.client.get(reverse("dashboard:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="/static/css/tailwind.css"')
        self.assertNotContains(response, "cdn.tailwindcss.com")
        self.assertEqual(response.context["total_sales"], Decimal("200.00"))
        self.assertEqual(response.context["paid_order_count"], 1)
        self.assertEqual(response.context["average_order_value"], Decimal("200.00"))
        self.assertEqual(len(response.context["top_products"]), 1)
        self.assertEqual(response.context["top_products"][0]["units_sold"], 2)
        self.assertEqual(response.context["sales_axis_ticks"][0]["value"], Decimal("200"))
        self.assertEqual(response.context["sales_chart"][-1]["height_percent"], 100)
        self.assertTrue(response.context["has_sales_chart_data"])
        self.assertContains(response, "Each bar represents one day")

    def test_sales_chart_shows_clear_empty_state(self):
        response = self.client.get(reverse("dashboard:home"))

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["has_sales_chart_data"])
        self.assertContains(response, "No paid sales in this period.")
        self.assertEqual(response.context["sales_axis_ticks"][0]["label"], "₹0")

    def test_staff_can_download_a5_packing_invoice(self):
        order = self.create_order("ORD-PACKING1", Decimal("160.00"))
        self.create_order_item(order)

        response = self.client.get(
            reverse(
                "orders_dashboard:download_packing_invoice",
                args=[order.order_number],
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertIn(
            f'filename="Packing_Invoice_{order.order_number}.pdf"',
            response["Content-Disposition"],
        )
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF-"))

    def test_order_list_links_to_each_packing_invoice(self):
        order = self.create_order("ORD-PACKING2", Decimal("160.00"))

        response = self.client.get(reverse("orders_dashboard:order_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            reverse(
                "orders_dashboard:download_packing_invoice",
                args=[order.order_number],
            ),
        )

    def test_dashboard_shows_returns_and_low_stock_alerts(self):
        order = self.create_order(
            "ORD-RETURN1",
            Decimal("100.00"),
            order_status=Order.OrderStatus.DELIVERED,
        )
        self.create_order_item(order, quantity=1, total_price=Decimal("100.00"))
        ReturnRequest.objects.create(
            order=order,
            reason="Sizing issue",
        )

        response = self.client.get(reverse("dashboard:home"))

        self.assertEqual(response.context["pending_return_count"], 1)
        self.assertEqual(response.context["low_stock_count"], 1)
        self.assertEqual(response.context["low_stock_variants"][0].pk, self.variant.pk)

# Create your tests here.
