from django.test import TestCase, Client
from django.contrib.auth.models import User
from .models import Brand, Category, Product, Favorite, Cart, CartItem, Order, OrderItem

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



class ProductAPITest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Крем", slug="cream")
        self.brand = Brand.objects.create(name="TestBrand", slug="testbrand", country="Россия")
        self.product = Product.objects.create(
            title="Крем для лица",
            price=1500,
            stock=10,
            category=self.category,
            brand=self.brand,
        )
        self.client = Client()

    def test_product_list(self):
        response = self.client.get('/api/products/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['total_products'], 1)

    def test_product_search_case_insensitive(self):
        response = self.client.get('/api/products/?search=крем')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['total_products'], 1)

    def test_product_detail(self):
        response = self.client.get(f'/api/products/{self.product.id}/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['title'], "Крем для лица")

    def test_create_product_requires_admin(self):
        response = self.client.post('/api/products/create/', {
            'title': 'Новый товар',
            'price': 1000,
            'category_id': self.category.id,
            'brand_id': self.brand.id,
        }, content_type='application/json')
        self.assertEqual(response.status_code, 403)


class AuthTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_register(self):
        response = self.client.post('/api/auth/register/', {
            'username': 'newuser',
            'password': 'secret123',
            'email': 'test@test.com',
        }, content_type='application/json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(User.objects.count(), 1)

    def test_login(self):
        User.objects.create_user(username='user1', password='secret123')
        response = self.client.post('/api/auth/login/', {
            'username': 'user1',
            'password': 'secret123',
        }, content_type='application/json')
        self.assertEqual(response.status_code, 200)


class CartAndFavoriteTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='user1', password='secret123')
        self.category = Category.objects.create(name="Крем", slug="cream")
        self.brand = Brand.objects.create(name="TestBrand", slug="testbrand")
        self.product = Product.objects.create(
            title="Крем для лица",
            price=1500,
            stock=10,
            category=self.category,
            brand=self.brand,
        )
        self.client = Client()

    def test_cart_requires_login(self):
        response = self.client.get('/api/cart/')
        self.assertEqual(response.status_code, 401)

    def test_cart_add_and_view(self):
        self.client.force_login(self.user)
        response = self.client.post(f'/api/cart/add/{self.product.id}/')
        self.assertEqual(response.status_code, 201)

        response = self.client.get('/api/cart/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data['items']), 1)
        self.assertEqual(data['items'][0]['quantity'], 1)

    def test_favorites_add_and_view(self):
        self.client.force_login(self.user)
        response = self.client.post(f'/api/favorites/add/{self.product.id}/')
        self.assertEqual(response.status_code, 201)

        response = self.client.get('/api/favorites/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data['favorites']), 1)


class OrderTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='user1', password='secret123')
        self.category = Category.objects.create(name="Крем", slug="cream")
        self.brand = Brand.objects.create(name="TestBrand", slug="testbrand")
        self.product = Product.objects.create(
            title="Крем для лица",
            price=1500,
            stock=10,
            category=self.category,
            brand=self.brand,
        )
        self.client = Client()

    def test_create_order_from_cart(self):
        self.client.force_login(self.user)
        self.client.post(f'/api/cart/add/{self.product.id}/')

        response = self.client.post('/api/orders/create/')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(OrderItem.objects.count(), 1)

    def test_order_history(self):
        self.client.force_login(self.user)
        self.client.post(f'/api/cart/add/{self.product.id}/')
        self.client.post('/api/orders/create/')

        response = self.client.get('/api/orders/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data['orders']), 1)