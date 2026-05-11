from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from .models import FichaMedica, Medicamento, Alergia

class FichaModelTest(TestCase):
    def setUp(self):
        # creamos una ficha de prueba
        self.ficha = FichaMedica.objects.create(
            usuario_id=1,
            peso=70,
            altura=170
        )

    def test_calculo_imc(self):
        # prueba que el imc se calcula bien
        self.assertEqual(self.ficha.imc, 24.22)

    def test_creacion_ficha(self):
        # valida que la ficha se guarda correctamente
        self.assertEqual(self.ficha.usuario_id, 1)

class FichaApiTest(APITestCase):
    def setUp(self):
        # preparamos datos para la api
        Medicamento.objects.create(codigo="MED1", nombre="Paracetamol")
        Alergia.objects.create(nombre="Polen", tipo="AMBIENTAL")

    def test_lista_medicamentos(self):
        # verifica que la lista de medicamentos carga bien
        response = self.client.get('/api/ficha/medicamentos/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_crear_alergia_valida(self):
        # prueba crear una alergia con datos correctos
        data = {"nombre": "Mani", "tipo": "ALIMENTARIA", "descripcion": "Grave"}
        response = self.client.post('/api/ficha/alergia/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_crear_ficha_invalida(self):
        # valida que no acepta fichas sin usuario_id
        data = {"peso": 80}
        response = self.client.post('/api/ficha/ficha/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
