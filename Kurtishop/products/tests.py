from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from categories.models import Category
from .models import Color, Product, ProductVariant, Size


class ProductDashboardTests(TestCase):
    def setUp(self):
        self.staff_user = get_user_model().objects.create_user(
            username="product-admin",
            password="test-password",
            is_staff=True,
        )
        self.category = Category.objects.create(name="Test Category")
        self.size = Size.objects.create(name="M")
        self.color = Color.objects.create(name="Blue")

    def test_create_product_saves_active_variant_and_shows_confirmation(self):
        self.client.force_login(self.staff_user)
        response = self.client.post(
            reverse("products_dashboard:product_create"),
            {
                "category": self.category.pk,
                "name": "Test Product",
                "is_active": "on",
                "variants-TOTAL_FORMS": "1",
                "variants-INITIAL_FORMS": "0",
                "variants-MIN_NUM_FORMS": "0",
                "variants-MAX_NUM_FORMS": "1000",
                "variants-0-size": self.size.pk,
                "variants-0-color": self.color.pk,
                "variants-0-price": "100.00",
                "variants-0-discount_percentage": "0",
                "variants-0-stock": "5",
                "variants-0-is_active": "on",
                "attributes-TOTAL_FORMS": "1",
                "attributes-INITIAL_FORMS": "0",
                "attributes-MIN_NUM_FORMS": "0",
                "attributes-MAX_NUM_FORMS": "1000",
                "attributes-0-name": "",
                "attributes-0-value": "",
            },
        )

        product = Product.objects.get(name="Test Product")
        variant = ProductVariant.objects.get(product=product)

        self.assertRedirects(
            response,
            reverse("products_dashboard:product_list"),
            fetch_redirect_response=False,
        )
        self.assertTrue(variant.is_active)
        self.assertContains(
            self.client.get(reverse("products_dashboard:product_list")),
            "Product created successfully!",
        )
        customer_listing = self.client.get(reverse("product_list"))
        self.assertIn(
            product.pk,
            [listed_variant.product_id for listed_variant in customer_listing.context["products"]],
        )

    def test_variant_active_control_is_shown_and_checked_on_create_form(self):
        self.client.force_login(self.staff_user)
        response = self.client.get(reverse("products_dashboard:product_create"))

        self.assertContains(response, 'name="variants-0-is_active"')
        self.assertRegex(
            response.content.decode(),
            r'name="variants-0-is_active"[^>]*checked',
        )


class ProductDetailPageTests(TestCase):
    def test_product_detail_renders_mobile_purchase_controls(self):
        category = Category.objects.create(name="Detail Category")
        size = Size.objects.create(name="M")
        color = Color.objects.create(name="Green")
        product = Product.objects.create(
            category=category,
            name="Detail Test Product",
        )
        ProductVariant.objects.create(
            product=product,
            size=size,
            color=color,
            price="100.00",
            stock=3,
        )

        response = self.client.get(
            reverse("product_detail", kwargs={"slug": product.slug})
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="/static/css/tailwind.css"')
        self.assertNotContains(response, "cdn.tailwindcss.com")
        self.assertContains(response, 'id="add-to-cart-btn"')
        self.assertContains(response, "flex-col gap-4 sm:flex-row")
        self.assertContains(response, 'aria-pressed="true"')
