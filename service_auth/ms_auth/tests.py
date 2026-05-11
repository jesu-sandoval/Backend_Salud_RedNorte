from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Usuario, Rol

class AuthModelTest(TestCase):
    def setUp(self):
        # creamos un rol de prueba
        self.rol = Rol.objects.create(nombre="PACIENTE")
        # creamos un usuario de prueba
        self.user = Usuario.objects.create_user(
            email="test@test.com",
            username="testuser",
            password="password123",
            rut="12345678-9",
            rol=self.rol
        )

    def test_creacion_usuario(self):
        # prueba que el usuario se crea bien
        self.assertEqual(self.user.email, "test@test.com")
        self.assertEqual(self.user.rol.nombre, "PACIENTE")

class AuthApiTest(APITestCase):
    def setUp(self):
        # preparamos un usuario para la api
        self.rol = Rol.objects.create(nombre="ADMIN")
        self.user = Usuario.objects.create_user(
            email="admin@test.com",
            username="adminuser",
            password="password123",
            rut="98765432-1",
            rol=self.rol
        )

    def test_login_endpoint(self):
        # verifica que el login devuelve un token
        data = {"email": "admin@test.com", "password": "password123"}
        response = self.client.post('/api/auth/login/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)

    def test_perfil_usuario(self):
        # verifica que se puede ver el perfil del usuario
        self.client.force_authenticate(user=self.user)
        response = self.client.get(f'/api/auth/usuario/{self.user.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], "admin@test.com")
