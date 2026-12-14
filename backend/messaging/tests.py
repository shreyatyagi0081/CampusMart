from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from categories.models import Category
from products.models import Product
from messaging.models import Conversation


class ConversationTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.buyer = user_model.objects.create_user(username='buyer', password='StrongPass123')
        self.seller = user_model.objects.create_user(username='seller', password='StrongPass123')
        self.other = user_model.objects.create_user(username='other', password='StrongPass123')
        category, _ = Category.objects.get_or_create(name='Books', slug='books')
        self.product = Product.objects.create(
            seller=self.seller, category=category, title='Biology', description='Textbook',
            price='90', condition='good',
        )

    def test_only_conversation_participants_can_read_and_send(self):
        self.client.force_authenticate(self.buyer)
        created = self.client.post('/api/conversations/', {'product': self.product.id})
        self.assertEqual(created.status_code, 201)
        conversation_id = created.data['id']
        repeated = self.client.post('/api/conversations/', {'product': self.product.id})
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(repeated.data['id'], conversation_id)

        sent = self.client.post(f'/api/conversations/{conversation_id}/send/', {'content': 'Is this available?'})
        self.assertEqual(sent.status_code, 200)
        self.assertEqual(len(sent.data['messages']), 1)

        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(f'/api/conversations/{conversation_id}/').status_code, 404)
        self.assertEqual(self.client.post(f'/api/conversations/{conversation_id}/send/', {'content': 'hello'}).status_code, 404)

        self.client.force_authenticate(self.seller)
        self.assertEqual(self.client.get('/api/conversations/').data['count'], 1)
        self.assertEqual(self.client.post(f'/api/conversations/{conversation_id}/send/', {'content': 'Yes'}).status_code, 200)

    def test_seller_cannot_message_themself(self):
        self.client.force_authenticate(self.seller)
        self.assertEqual(self.client.post('/api/conversations/', {'product': self.product.id}).status_code, 400)
