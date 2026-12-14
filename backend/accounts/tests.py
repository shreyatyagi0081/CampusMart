from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase


class AuthenticationTests(APITestCase):
    def test_registration_and_profile(self):
        response = self.client.post('/api/auth/register/', {'username': 'student1', 'email': 'student1@example.com', 'password': 'StrongPass123'})
        self.assertEqual(response.status_code, 201)
        user = get_user_model().objects.get(username='student1')
        self.assertTrue(user.profile)

    def test_login_returns_tokens(self):
        get_user_model().objects.create_user(username='student2', password='StrongPass123')
        response = self.client.post('/api/auth/login/', {'username': 'student2', 'password': 'StrongPass123'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        refreshed = self.client.post('/api/auth/refresh/', {'refresh': response.data['refresh']})
        self.assertEqual(refreshed.status_code, 200)
        self.assertIn('access', refreshed.data)

    def test_profile_requires_jwt_and_updates_nested_profile(self):
        user = get_user_model().objects.create_user(username='profileuser', password='StrongPass123')
        self.assertEqual(self.client.get('/api/profile/').status_code, 401)
        login = self.client.post('/api/auth/login/', {'username': 'profileuser', 'password': 'StrongPass123'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        response = self.client.patch('/api/profile/', {'first_name': 'Campus', 'profile': {'college': 'North Campus'}}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['first_name'], 'Campus')
        self.assertEqual(response.data['profile']['college'], 'North Campus')

    def test_registration_rejects_weak_password(self):
        response = self.client.post('/api/auth/register/', {'username': 'weakuser', 'email': 'weak@example.com', 'password': 'password'})
        self.assertEqual(response.status_code, 400)

    def test_admin_and_api_docs_routes_are_available(self):
        self.assertEqual(self.client.get('/admin/login/').status_code, 200)
        self.assertEqual(self.client.get('/api/schema/').status_code, 200)
        self.assertEqual(self.client.get('/api/docs/').status_code, 200)

    def test_cors_preflight_allows_frontend_origin(self):
        response = self.client.options(
            '/api/products/',
            HTTP_ORIGIN='http://127.0.0.1:5173',
            HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET',
        )
        self.assertEqual(response['Access-Control-Allow-Origin'], 'http://127.0.0.1:5173')
