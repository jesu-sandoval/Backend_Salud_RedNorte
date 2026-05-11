from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Sucursal, Especialidad, Cita

class CitasModelTest(TestCase):
    def setUp(self):
        # creamos una sucursal y especialidad de prueba
        self.sucursal = Sucursal.objects.create(
            nombre="Centro Medico Norte",
            direccion="Calle 123",
            lat=-33.4,
            lng=-70.6
        )
        self.especialidad = Especialidad.objects.create(
            nombre="Medicina General"
        )

    def test_creacion_sucursal(self):
        # prueba que la sucursal se guarda bien
        self.assertEqual(self.sucursal.nombre, "Centro Medico Norte")

class CitasApiTest(APITestCase):
    def setUp(self):
        # preparamos datos basicos
        Sucursal.objects.create(nombre="Clinica A", direccion="Avenida A", lat=0, lng=0)
        Especialidad.objects.create(nombre="Pediatria")

    def test_lista_especialidades(self):
        # verifica que las especialidades cargan correctamente
        response = self.client.get('/api/citas/especialidades/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_lista_sucursales(self):
        # verifica que las sucursales cargan correctamente
        response = self.client.get('/api/citas/sucursales/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_crear_cita_invalida(self):
        # prueba que no se puede crear una cita sin datos
        data = {}
        response = self.client.post('/api/citas/citas/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
