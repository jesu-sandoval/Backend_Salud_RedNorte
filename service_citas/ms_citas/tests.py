from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Sucursal, Especialidad, PersonalClinico, ProcedimientoTipo, Cita, BloqueAtencion
from django.core.exceptions import ValidationError
import datetime

# Pruebas para los modelos del sistema de Citas
class ModelTests(TestCase):
    def setUp(self):
        # Configuración de datos maestros para las pruebas
        self.sucursal = Sucursal.objects.create(nombre="Central", direccion="Calle 1", lat=0, lng=0)
        self.especialidad = Especialidad.objects.create(nombre="Cardiologia")
        self.medico = PersonalClinico.objects.create(usuario_id=1, sucursal=self.sucursal, registro_profesional="REG123")
        self.tipo_proc = ProcedimientoTipo.objects.create(nombre="Consulta", especialidad=self.especialidad, precio_base=10000)

    def test_cita_es_editable(self):
        # Verifica que una cita solo sea editable si no está finalizada o cancelada
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=2,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date.today(),
            hora_cita=datetime.time(10, 0),
            estado='reservada'
        )
        self.assertTrue(cita.es_editable)
        cita.estado = 'completada'
        cita.save()
        self.assertFalse(cita.es_editable)
        

# Pruebas para los endpoints de la API de Citas
class CitasAPITests(APITestCase):
    def setUp(self):
        self.sucursal = Sucursal.objects.create(nombre="Central", direccion="Calle 1", lat=0, lng=0)
        self.especialidad = Especialidad.objects.create(nombre="Cardiologia")
        self.medico = PersonalClinico.objects.create(usuario_id=1, sucursal=self.sucursal, registro_profesional="REG123")
        self.tipo_proc = ProcedimientoTipo.objects.create(nombre="Consulta", especialidad=self.especialidad, precio_base=10000)
        

    def test_create_cita(self):
        #fechafutura
        fecha_futura = (datetime.date.today() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        data = {
            "sucursal": self.sucursal.id,
            "personal": self.medico.id,
            "paciente_id": 5,
            "procedimiento_tipo": self.tipo_proc.id,
            "fecha_cita": fecha_futura,
            "hora_cita": "11:00:00",
            "estado": "reservada"
        }
        response = self.client.post('/api/citas/citas/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

