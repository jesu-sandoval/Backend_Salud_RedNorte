from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Usuario, Rol

# Pruebas para los modelos de autenticación
class ModelTests(TestCase):
    def test_create_rol(self):
        # Verifica que se pueda crear un rol y su representación en string sea correcta
        rol = Rol.objects.create(nombre="Paciente")
        self.assertEqual(str(rol), "Paciente")

    def test_create_usuario(self):
        # Verifica la creación de un usuario con un rol asociado
        rol = Rol.objects.create(nombre="Medico")
        user = Usuario.objects.create_user(
            username="testuser",
            email="test@example.com",
            rut="12345678-9",
            password="password123",
            rol=rol
        )
        self.assertEqual(user.email, "test@example.com")
        self.assertEqual(user.rol.nombre, "Medico")

# Pruebas para los endpoints de la API de autenticación
class AuthAPITests(APITestCase):
    def setUp(self):
        # Configuración inicial para cada prueba
        self.rol_admin = Rol.objects.create(nombre="Administrador")
        # El viewset usa EsAdministrador, que verifica si el rol es 'Administrador'
        self.admin_user = Usuario.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            rut="1-1",
            password="adminpassword",
            rol=self.rol_admin
        )
        self.rol_paciente = Rol.objects.create(nombre="Paciente")

    def test_user_registration(self):
        # Prueba el registro de un nuevo usuario
        data = {
            "username": "newuser",
            "email": "new@example.com",
            "password": "newpassword123",
            "rut": "22222222-2",
            "first_name": "New",
            "last_name": "User",
            "rol": self.rol_paciente.id
        }
        response = self.client.post('/api/auth/usuario/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Usuario.objects.filter(email="new@example.com").count(), 1)

    def test_login(self):
        # Prueba el inicio de sesión y la obtención de tokens JWT
        data = {
            "email": "admin@example.com",
            "password": "adminpassword"
        }
        response = self.client.post('/api/auth/login/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_list_users_permissions(self):
        # Prueba las restricciones de acceso al listado de usuarios
        # Intento sin autenticación: debe fallar (401)
        response = self.client.get('/api/auth/usuario/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        # Intento como administrador: debe tener éxito (200)
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get('/api/auth/usuario/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
