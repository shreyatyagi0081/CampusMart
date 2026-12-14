from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from categories.models import Category
from products.models import Product
from orders.models import Order, OrderItem
from reviews.models import Review


class OrderAndReviewTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.buyer = user_model.objects.create_user(username='buyer', password='StrongPass123')
        self.seller = user_model.objects.create_user(username='seller', password='StrongPass123')
        self.other = user_model.objects.create_user(username='other', password='StrongPass123')
        category, _ = Category.objects.get_or_create(name='Books', slug='books')
        self.product = Product.objects.create(
            seller=self.seller, category=category, title='Physics', description='Textbook',
            price='200', condition='good',
        )

    def create_order(self):
        self.product.quantity = 0
        self.product.is_available = False
        self.product.save(update_fields=['quantity', 'is_available'])
        order = Order.objects.create(buyer=self.buyer, status='pending')
        OrderItem.objects.create(order=order, product=self.product, quantity=1, price=self.product.price)
        return order

    def test_order_visibility_and_status_permissions(self):
        order = self.create_order()
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get('/api/orders/').data['count'], 0)
        self.assertEqual(self.client.patch(f'/api/orders/{order.id}/', {'status': 'completed'}).status_code, 404)

        self.client.force_authenticate(self.buyer)
        self.assertEqual(self.client.patch(f'/api/orders/{order.id}/', {'status': 'confirmed'}).status_code, 403)
        self.assertEqual(self.client.patch(f'/api/orders/{order.id}/', {'status': 'cancelled'}).status_code, 200)
        self.product.refresh_from_db()
        self.assertTrue(self.product.is_available)
        self.assertEqual(self.product.quantity, 1)

        order.status = 'pending'
        order.save()
        self.client.force_authenticate(self.seller)
        self.assertEqual(self.client.get('/api/orders/').data['count'], 1)
        self.assertEqual(self.client.patch(f'/api/orders/{order.id}/', {'status': 'confirmed'}).status_code, 200)
        self.assertEqual(self.client.patch(f'/api/orders/{order.id}/', {'status': 'completed'}).status_code, 200)

    def test_review_requires_completed_purchase_and_cannot_be_modified(self):
        order = self.create_order()
        self.client.force_authenticate(self.buyer)
        payload = {'order': order.id, 'rating': 5, 'comment': 'Great seller'}
        self.assertEqual(self.client.post('/api/reviews/', payload).status_code, 400)

        order.status = 'completed'
        order.save()
        created = self.client.post('/api/reviews/', payload)
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data['seller'], self.seller.id)
        self.assertEqual(self.client.post('/api/reviews/', payload).status_code, 400)
        self.assertEqual(self.client.delete(f'/api/reviews/{created.data["id"]}/').status_code, 405)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.patch(f'/api/reviews/{created.data["id"]}/', {'rating': 1}).status_code, 405)
        self.assertEqual(Review.objects.count(), 1)
