from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from categories.models import Category
from products.models import Product
from orders.models import Order, OrderItem


class DashboardTests(APITestCase):
    def test_dashboard_reports_buyer_and_seller_activity(self):
        user_model = get_user_model()
        buyer = user_model.objects.create_user(username='buyer', password='StrongPass123')
        seller = user_model.objects.create_user(username='seller', password='StrongPass123')
        category, _ = Category.objects.get_or_create(name='Books', slug='books')
        product = Product.objects.create(
            seller=seller, category=category, title='Chemistry', description='Text',
            price='50', condition='good',
        )
        order = Order.objects.create(buyer=buyer, status='pending')
        OrderItem.objects.create(order=order, product=product, price=product.price)

        self.assertEqual(self.client.get('/api/dashboard/').status_code, 401)
        self.client.force_authenticate(seller)
        stats = self.client.get('/api/dashboard/').data
        self.assertEqual(stats['listed_products'], 1)
        self.assertEqual(stats['pending_sales'], 1)

        self.client.force_authenticate(buyer)
        stats = self.client.get('/api/dashboard/').data
        self.assertEqual(stats['purchases'], 1)
        self.assertEqual(stats['pending_orders'], 1)
