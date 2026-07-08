from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from .models import FichaMedica, Alergia, EnfermedadCie10, LogAccesoFicha
from django.contrib.auth.models import User

# Pruebas para los modelos de Ficha Médica
class ModelTests(TestCase):
    def test_imc_calculation(self):
        # Verifica que el cálculo del IMC sea correcto basado en peso y altura
        ficha = FichaMedica.objects.create(
            usuario_id=1,
            peso=70.0,
            altura=170.0
        )
        # IMC = 70 / (1.7 * 1.7) = 70 / 2.89 = 24.22
        self.assertEqual(ficha.imc, 24.22)

    def test_imc_zero_values(self):
        # Verifica que el IMC sea 0 si no hay datos de peso o altura
        ficha = FichaMedica.objects.create(usuario_id=2)
        self.assertEqual(ficha.imc, 0.0)

# Pruebas para la API de Fichas Médicas
class FichaAPITests(APITestCase):
    def setUp(self):
        # Configuración inicial: crear un usuario médico simulado para las pruebas
        self.user = User.objects.create_user(username="testdr", password="password")
        self.client.force_authenticate(user=self.user)
        
        self.alergia = Alergia.objects.create(nombre="Polen", tipo="AMBIENTAL")
        self.enfermedad = EnfermedadCie10.objects.create(codigo="J45", descripcion="Asma", nivel_riesgo="Medio")
        self.ficha = FichaMedica.objects.create(usuario_id=1, peso=80, altura=180)

    def test_get_ficha(self):
        # Prueba la obtención de una ficha específica y verifica el registro de acceso
        response = self.client.get(f'/api/ficha/ficha/{self.ficha.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['usuario_id'], 1)
        # Verificar que se creó el log de acceso automáticamente
        self.assertTrue(LogAccesoFicha.objects.filter(ficha=self.ficha, accion='VER').exists())

    def test_create_ficha(self):
        # Prueba la creación de una nueva ficha médica
        data = {
            "usuario_id": 10,
            "peso": 65,
            "altura": 160,
            "grupo_sanguineo": "O+"
        }
        response = self.client.post('/api/ficha/ficha/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        # Verificar log de creación
        self.assertTrue(LogAccesoFicha.objects.filter(usuario_id=self.user.id, accion='CREAR').exists())



    def test_filter_ficha_by_user(self):
        # Prueba el filtrado de fichas por usuario_id (considerando paginación)
        response = self.client.get('/api/ficha/ficha/?usuario_id=1')
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['usuario_id'], 1)
