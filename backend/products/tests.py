from django.test import TestCase

from rest_framework.test import APITestCase


class ProductAPITests(APITestCase):
    fixtures = ["sample_products.json"]

    def test_product_list(self):
        response = self.client.get("/api/v1/products/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)
    def test_product_search(self):
        response = self.client.get(
            "/api/v1/products/",
            {"search": "شومیز"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["name"],
            "شومیز سفید زنانه"
        )
    def test_category_list(self):
        response = self.client.get("/api/v1/categories/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)

        names = []
        for category in response.data:
            names.append(category["name"])

        self.assertIn("شومیز", names)
        self.assertIn("تیشرت", names)
    def test_product_price_ordering(self):
        ascending = self.client.get(
            "/api/v1/products/",
            {"ordering": "price"}
        )

        descending = self.client.get(
            "/api/v1/products/",
            {"ordering": "-price"}
        )

        self.assertEqual(ascending.status_code, 200)
        self.assertEqual(descending.status_code, 200)

        self.assertEqual(
            [product["price"] for product in ascending.data],
            [850000, 1450000]
        )

        self.assertEqual(
            [product["price"] for product in descending.data],
            [1450000, 850000]
        )
    def test_product_category_filter(self):
        response = self.client.get(
            "/api/v1/products/",
            {"category": 2}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

        self.assertEqual(
            response.data[0]["name"],
            "تیشرت صورتی زنانه"
        )

        self.assertEqual(
            response.data[0]["category"]["id"],
            2
        )
    def test_product_detail(self):
        response = self.client.get("/api/v1/products/1/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], 1)
        self.assertEqual(
            response.data["name"],
            "شومیز سفید زنانه"
        )
        self.assertEqual(response.data["price"], 850000)

        self.assertEqual(len(response.data["variants"]), 2)
    def test_inactive_product_is_hidden(self):
        from .models import Product

        product = Product.objects.get(pk=1)
        product.is_active = False
        product.save()

        list_response = self.client.get("/api/v1/products/")
        detail_response = self.client.get("/api/v1/products/1/")

        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(len(list_response.data), 1)
        self.assertEqual(list_response.data[0]["id"], 2)

        self.assertEqual(detail_response.status_code, 404)
    def test_nonexistent_product_returns_404(self):
        response = self.client.get(
            "/api/v1/products/9999/"
        )

        self.assertEqual(response.status_code, 404)