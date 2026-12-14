from io import BytesIO
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.files.storage import default_storage
from PIL import Image
from rest_framework.test import APITestCase
from uuid import uuid4
from categories.models import Category
from .models import Product


class ProductTests(APITestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username='seller', password='StrongPass123')
        self.category, _ = Category.objects.get_or_create(name='Books', slug='books')

    def test_owner_can_create_and_edit_product(self):
        self.client.force_authenticate(self.owner)
        created = self.client.post('/api/products/', {'title': 'Data Structures', 'description': 'Good condition', 'price': '250', 'condition': 'good', 'quantity': 4, 'category': self.category.id})
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data['quantity'], 4)
        self.assertEqual(created.data['seller_name'], self.owner.username)
        product = Product.objects.get(title='Data Structures')
        updated = self.client.patch(f'/api/products/{product.id}/', {'price': '200'})
        self.assertEqual(updated.status_code, 200)

    def test_non_owner_cannot_edit_product(self):
        product = Product.objects.create(seller=self.owner, category=self.category, title='Book', description='Text', price='100', condition='good')
        other = get_user_model().objects.create_user(username='other', password='StrongPass123')
        self.client.force_authenticate(other)
        response = self.client.patch(f'/api/products/{product.id}/', {'title': 'Changed'})
        self.assertEqual(response.status_code, 403)

    def test_search_filter_and_owner_image_upload(self):
        self.client.force_authenticate(self.owner)
        product = Product.objects.create(
            seller=self.owner, category=self.category, title='Linear Algebra',
            description='Course book', price='150', condition='good',
        )
        self.assertEqual(self.client.get('/api/products/?search=Linear').data['count'], 1)
        self.assertEqual(self.client.get(f'/api/products/?category={self.category.id}').data['count'], 1)
        self.assertEqual(self.client.get('/api/products/?price__gte=151').data['count'], 0)
        output = BytesIO()
        Image.new('RGB', (1, 1), color='white').save(output, format='PNG')
        png = output.getvalue()
        image = SimpleUploadedFile(f'cover-{uuid4().hex}.png', png, content_type='image/png')
        response = self.client.post(f'/api/products/{product.id}/images/', {'image': image, 'is_primary': 'true'}, format='multipart')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(product.images.exists())
        image_path = response.data['image'].split('/media/', 1)[1]
        try:
            self.assertTrue(default_storage.exists(image_path))
            with default_storage.open(image_path, 'rb') as uploaded:
                self.assertEqual(uploaded.read(), png)
        finally:
            default_storage.delete(image_path)
        self.assertEqual(self.client.get('/api/products/').data['count'], 1)
        product.is_available = False
        product.save()
        self.assertEqual(self.client.get('/api/products/').data['count'], 0)

    def test_available_listing_requires_positive_quantity(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post('/api/products/', {
            'title': 'Stockless Book',
            'description': 'No copies left',
            'price': '100',
            'condition': 'good',
            'quantity': 0,
            'category': self.category.id,
        })
        self.assertEqual(response.status_code, 400, response.data)

    def test_only_owner_can_upload_images_or_delete_product(self):
        product = Product.objects.create(
            seller=self.owner, category=self.category, title='Book', description='Text',
            price='100', condition='good',
        )
        other = get_user_model().objects.create_user(username='other', password='StrongPass123')
        self.client.force_authenticate(other)
        self.assertEqual(self.client.post(f'/api/products/{product.id}/images/', {}).status_code, 403)
        self.assertEqual(self.client.delete(f'/api/products/{product.id}/').status_code, 403)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.delete(f'/api/products/{product.id}/').status_code, 204)
