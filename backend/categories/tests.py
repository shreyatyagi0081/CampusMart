from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from categories.models import Category


class CategoryTests(APITestCase):
    def test_default_categories_exist_and_public_filtering_works(self):
        response = self.client.get('/api/categories/')
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.data['count'], 8)

        inactive = Category.objects.create(name='Hidden', slug='hidden', is_active=False)
        self.assertNotIn(inactive.id, [category['id'] for category in response.data['results']])

    def test_only_admin_can_manage_categories(self):
        student = get_user_model().objects.create_user(username='student', password='StrongPass123')
        self.client.force_authenticate(student)
        self.assertEqual(self.client.post('/api/categories/', {'name': 'New', 'slug': 'new'}).status_code, 403)

        admin = get_user_model().objects.create_superuser(username='admin', password='StrongPass123')
        self.client.force_authenticate(admin)
        self.assertEqual(self.client.post('/api/categories/', {'name': 'New', 'slug': 'new'}).status_code, 201)
