from django.contrib.auth import get_user_model
from decimal import Decimal
from rest_framework.test import APITestCase
from categories.models import Category
from products.models import Product
from cart.models import CartItem


class CartWorkflowTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.buyer = user_model.objects.create_user(username='buyer', password='StrongPass123')
        self.seller = user_model.objects.create_user(username='seller', password='StrongPass123')
        self.category, _ = Category.objects.get_or_create(name='Books', slug='books')
        self.product = Product.objects.create(
            seller=self.seller, category=self.category, title='Calculus', description='Used textbook',
            price='125.50', condition='good', quantity=3,
        )
        self.client.force_authenticate(self.buyer)

    def test_cart_add_update_remove_and_checkout(self):
        response = self.client.post('/api/cart/add/', {'product': self.product.id, 'quantity': 1})
        self.assertEqual(response.status_code, 200)
        item = CartItem.objects.get(cart__user=self.buyer, product=self.product)

        updated = self.client.patch(f'/api/cart/item/{item.id}/', {'quantity': 3})
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data['total'], Decimal('376.50'))
        self.assertEqual(self.client.patch(f'/api/cart/item/{item.id}/', {'quantity': 0}).status_code, 400)
        self.assertEqual(self.client.delete(f'/api/cart/item/{item.id}/').status_code, 200)
        self.assertFalse(CartItem.objects.filter(id=item.id).exists())
        self.client.post('/api/cart/add/', {'product': self.product.id, 'quantity': 3})

        placed = self.client.post('/api/orders/', {})
        self.assertEqual(placed.status_code, 201)
        self.assertEqual(placed.data['orders'][0]['total'], '376.50')
        self.product.refresh_from_db()
        self.assertFalse(self.product.is_available)
        self.assertEqual(self.product.quantity, 0)
        self.assertFalse(CartItem.objects.filter(cart__user=self.buyer).exists())
        self.assertEqual(self.client.post('/api/orders/', {}).status_code, 400)

    def test_cart_cannot_exceed_available_stock(self):
        self.product.quantity = 2
        self.product.save()
        self.assertEqual(
            self.client.post('/api/cart/add/', {'product': self.product.id, 'quantity': 3}).status_code,
            400,
        )
        self.client.post('/api/cart/add/', {'product': self.product.id, 'quantity': 2})
        item = CartItem.objects.get(cart__user=self.buyer, product=self.product)
        self.assertEqual(
            self.client.patch(f'/api/cart/item/{item.id}/', {'quantity': 3}).status_code,
            400,
        )

    def test_cart_rejects_unavailable_and_own_listings(self):
        self.product.is_available = False
        self.product.save()
        self.assertEqual(self.client.post('/api/cart/add/', {'product': self.product.id}).status_code, 400)
        self.product.is_available = True
        self.product.seller = self.buyer
        self.product.save()
        self.assertEqual(self.client.post('/api/cart/add/', {'product': self.product.id}).status_code, 400)
