from django.test import RequestFactory, TestCase
from django.urls import reverse

from categories.models import Category
from .context_processors import breadcrumbs


class BreadcrumbTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Festive Wear")
        self.factory = RequestFactory()

    def test_shop_breadcrumb_uses_product_list_url(self):
        request = self.factory.get(reverse("product_list"))

        result = breadcrumbs(request)

        self.assertEqual(
            result["breadcrumbs"][1],
            {"name": "Shop", "url": reverse("product_list")},
        )

    def test_category_breadcrumb_uses_product_list_url_with_filter(self):
        request = self.factory.get(
            reverse("product_list"),
            {"category": self.category.slug},
        )

        result = breadcrumbs(request)

        self.assertEqual(
            result["breadcrumbs"][2],
            {
                "name": self.category.name,
                "url": f"{reverse('product_list')}?category={self.category.slug}",
            },
        )
