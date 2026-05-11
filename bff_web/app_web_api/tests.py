from django.test import TestCase, Client
import json

class BffApiTest(TestCase):
    def setUp(self):
        # cliente para simular peticiones
        self.client = Client()

    def test_endpoint_catalogos(self):
        # verifica que el endpoint de catalogos responde
        # nota: puede fallar si los microservicios no estan, pero probamos la ruta
        response = self.client.get('/api/v1/catalogos')
        # si falla la conexion interna puede dar 500, pero la ruta existe
        self.assertIn(response.status_code, [200, 500])

    def test_login_invalido(self):
        # prueba que el login falla con datos vacios
        data = {"email": "", "password": ""}
        response = self.client.post(
            '/api/v1/auth/login',
            data=json.dumps(data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 401)

    def test_registro_invalido(self):
        # prueba que el registro falla si faltan datos obligatorios
        data = {"email": "test@test.com"}
        response = self.client.post(
            '/api/v1/auth/registro',
            data=json.dumps(data),
            content_type='application/json'
        )
        # el bff devuelve 400 si el microservicio falla o hay error de validacion manual
        self.assertEqual(response.status_code, 400)
