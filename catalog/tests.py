from django.test import TestCase
from .models import Brand, Category, Product


class ProductTest(TestCase):
    def test_create_product(self):
        c = Category.objects.create(name="Уход")
        b = Brand.objects.create(name="Clarins", country="Франция")
        p = Product.objects.create(
            title="Крем для лица",
            description="Увлажняющий",
            price=4200,
            stock=5,
            category=c,
            brand=b,
        )
        self.assertEqual(Product.objects.count(), 1)
        self.assertEqual(p.title, "Крем для лица")