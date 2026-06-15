from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from .models import (
    Sucursal, Especialidad, PersonalClinico, ProcedimientoTipo,
    Cita, BloqueAtencion, ListaEspera, OfertaListaEspera, Contacto
)
from .services import calcular_prioridad, obtener_dia_semana_es, confirmar_cita_paciente
from django.core.exceptions import ValidationError
from django.utils import timezone
import datetime

# pruebas de los modelos del sistema de citas
class ModelTests(TestCase):
    def setUp(self):
        # prepara los datos base que se usan en varias pruebas de modelos
        self.sucursal = Sucursal.objects.create(nombre="Central", direccion="Calle 1", lat=0, lng=0)
        self.especialidad = Especialidad.objects.create(nombre="Cardiologia")
        self.medico = PersonalClinico.objects.create(usuario_id=1, sucursal=self.sucursal, registro_profesional="REG123")
        self.tipo_proc = ProcedimientoTipo.objects.create(nombre="Consulta", especialidad=self.especialidad, precio_base=10000)

    def test_sucursal_str(self):
        # prueba que el texto de una sucursal sea su nombre
        self.assertEqual(str(self.sucursal), "Central")

    def test_especialidad_str(self):
        # prueba que el texto de una especialidad sea su nombre
        self.assertEqual(str(self.especialidad), "Cardiologia")

    def test_personal_clinico_str(self):
        # prueba que el texto del personal clinico incluya el id del usuario
        self.assertIn("1", str(self.medico))

    def test_procedimiento_tipo_str(self):
        # prueba que el texto del procedimiento incluya nombre y precio
        texto = str(self.tipo_proc)
        self.assertIn("Consulta", texto)
        self.assertIn("10000", texto)

    def test_contacto_str(self):
        # prueba que el texto de un contacto incluya el nombre y el estado
        contacto = Contacto.objects.create(
            nombre="Juan Perez",
            email="juan@example.com",
            mensaje="Hola necesito informacion"
        )
        texto = str(contacto)
        self.assertIn("Juan Perez", texto)
        self.assertIn("pendiente", texto)

    def test_cita_str(self):
        # prueba que el texto de una cita incluya el estado de la cita
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=2,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 1, 10),
            hora_cita=datetime.time(10, 0),
            estado='reservada'
        )
        self.assertIn("reservada", str(cita))

    def test_cita_es_editable(self):
        # prueba que una cita reservada sea editable y que una completada no lo sea
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=2,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 1, 11),
            hora_cita=datetime.time(10, 0),
            estado='reservada'
        )
        self.assertTrue(cita.es_editable)
        cita.estado = 'completada'
        cita.save()
        self.assertFalse(cita.es_editable)

    def test_cita_cancelada_no_es_editable(self):
        # prueba que una cita cancelada tampoco sea editable
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=3,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 1, 12),
            hora_cita=datetime.time(11, 0),
            estado='cancelada'
        )
        self.assertFalse(cita.es_editable)

    def test_lista_espera_estado_por_defecto(self):
        # prueba que una entrada de lista de espera quede pendiente y activa por defecto
        lista = ListaEspera.objects.create(
            paciente_id=5,
            especialidad=self.especialidad,
            hora_inicio_pref=datetime.time(8, 0),
            hora_fin_pref=datetime.time(18, 0),
            dias_preferidos="LUN,MAR"
        )
        self.assertEqual(lista.estado, 'pendiente')
        self.assertTrue(lista.activo)


# pruebas para las funciones del servicio de citas
class ServiceTests(TestCase):
    def setUp(self):
        # prepara datos base para las pruebas del servicio
        self.sucursal = Sucursal.objects.create(nombre="Norte", direccion="Av Norte 1", lat=0, lng=0)
        self.especialidad = Especialidad.objects.create(nombre="Pediatria")
        self.medico = PersonalClinico.objects.create(usuario_id=10, sucursal=self.sucursal, registro_profesional="REG999")
        self.tipo_proc = ProcedimientoTipo.objects.create(nombre="Control", especialidad=self.especialidad, precio_base=5000)

    def test_calcular_prioridad(self):
        # prueba que la prioridad se calcule sumando los tres factores correctamente
        resultado = calcular_prioridad(50, 2, 10)
        self.assertEqual(resultado, 50 + (2 * 20) + 10)

    def test_calcular_prioridad_cero(self):
        # prueba que cuando todos los valores son cero la prioridad sea cero
        self.assertEqual(calcular_prioridad(0, 0, 0), 0)

    def test_calcular_prioridad_solo_edad(self):
        # prueba que la prioridad funcione bien con solo puntos de edad
        self.assertEqual(calcular_prioridad(50, 0, 0), 50)

    def test_obtener_dia_semana_es_lunes(self):
        # prueba que un dia lunes se traduzca como LUN
        lunes = datetime.date(2026, 6, 15)
        self.assertEqual(obtener_dia_semana_es(lunes), "LUN")

    def test_obtener_dia_semana_es_miercoles(self):
        # prueba que un dia miercoles se traduzca como MIE
        miercoles = datetime.date(2026, 6, 17)
        self.assertEqual(obtener_dia_semana_es(miercoles), "MIE")

    def test_obtener_dia_semana_es_viernes(self):
        # prueba que un dia viernes se traduzca como VIE
        viernes = datetime.date(2026, 6, 19)
        self.assertEqual(obtener_dia_semana_es(viernes), "VIE")

    def test_confirmar_cita_paciente_ok(self):
        # prueba que se pueda confirmar una cita que esta en estado pendiente de confirmacion
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=99,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 3, 10),
            hora_cita=datetime.time(9, 0),
            estado='pendiente_confirmacion'
        )
        cita_confirmada = confirmar_cita_paciente(cita)
        self.assertEqual(cita_confirmada.estado, 'reservada')

    def test_confirmar_cita_estado_incorrecto(self):
        # prueba que no se pueda confirmar una cita que no esta en el estado correcto
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=98,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 3, 11),
            hora_cita=datetime.time(9, 0),
            estado='reservada'
        )
        with self.assertRaises(ValueError):
            confirmar_cita_paciente(cita)

    def test_confirmar_cita_con_oferta_actualiza_lista_espera(self):
        # prueba que al confirmar una cita la oferta y lista de espera se marquen como completadas
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=97,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 3, 12),
            hora_cita=datetime.time(10, 0),
            estado='pendiente_confirmacion'
        )
        lista = ListaEspera.objects.create(
            paciente_id=97,
            especialidad=self.especialidad,
            hora_inicio_pref=datetime.time(8, 0),
            hora_fin_pref=datetime.time(18, 0),
            dias_preferidos="LUN"
        )
        oferta = OfertaListaEspera.objects.create(
            lista_espera=lista,
            cita_propuesta=cita,
            fecha_expiracion=timezone.now() + timezone.timedelta(hours=24),
            estado='pendiente'
        )
        confirmar_cita_paciente(cita)
        oferta.refresh_from_db()
        lista.refresh_from_db()
        self.assertEqual(oferta.estado, 'aceptada')
        self.assertEqual(lista.estado, 'completada')
        self.assertFalse(lista.activo)


# pruebas para los endpoints de la api de citas
class CitasAPITests(APITestCase):
    def setUp(self):
        # prepara los datos base para las pruebas de la api
        self.sucursal = Sucursal.objects.create(nombre="Central", direccion="Calle 1", lat=0, lng=0)
        self.especialidad = Especialidad.objects.create(nombre="Cardiologia")
        self.medico = PersonalClinico.objects.create(usuario_id=1, sucursal=self.sucursal, registro_profesional="REG123")
        self.tipo_proc = ProcedimientoTipo.objects.create(nombre="Consulta", especialidad=self.especialidad, precio_base=10000)

    def test_create_cita(self):
        # prueba que se pueda crear una cita con todos los datos correctos
        data = {
            "sucursal": self.sucursal.id,
            "personal": self.medico.id,
            "paciente_id": 5,
            "procedimiento_tipo": self.tipo_proc.id,
            "fecha_cita": "2027-01-15",
            "hora_cita": "11:00:00",
            "estado": "reservada"
        }
        response = self.client.post('/api/citas/citas/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_cita_fecha_pasada_falla(self):
        # prueba que no se pueda crear una cita con una fecha que ya paso
        data = {
            "sucursal": self.sucursal.id,
            "personal": self.medico.id,
            "paciente_id": 5,
            "procedimiento_tipo": self.tipo_proc.id,
            "fecha_cita": "2020-01-01",
            "hora_cita": "10:00:00",
            "estado": "reservada"
        }
        response = self.client.post('/api/citas/citas/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_sucursales(self):
        # prueba que se pueda listar todas las sucursales
        response = self.client.get('/api/citas/sucursales/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_sucursal(self):
        # prueba que se pueda crear una nueva sucursal
        data = {"nombre": "Norte", "direccion": "Av Norte 1", "lat": 1.0, "lng": 1.0}
        response = self.client.post('/api/citas/sucursales/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_retrieve_sucursal(self):
        # prueba que se pueda obtener los datos de una sucursal por su id
        response = self.client.get(f'/api/citas/sucursales/{self.sucursal.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['nombre'], "Central")

    def test_list_especialidades(self):
        # prueba que se pueda listar las especialidades registradas
        response = self.client.get('/api/citas/especialidades/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_especialidad(self):
        # prueba que se pueda crear una nueva especialidad
        data = {"nombre": "Neurologia"}
        response = self.client.post('/api/citas/especialidades/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_especialidad_nombre_unico(self):
        # prueba que no se puedan crear dos especialidades con el mismo nombre
        data = {"nombre": "Cardiologia"}
        response = self.client.post('/api/citas/especialidades/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_personal_clinico(self):
        # prueba que se pueda listar todo el personal clinico
        response = self.client.get('/api/citas/personal-clinico/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filter_personal_clinico_por_usuario(self):
        # prueba que se pueda filtrar el personal por usuario_id y solo traiga los que coinciden
        response = self.client.get('/api/citas/personal-clinico/?usuario_id=1')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data
        resultados = data.get('results', data) if isinstance(data, dict) else data
        self.assertTrue(all(p['usuario_id'] == 1 for p in resultados))

    def test_list_procedimientos_tipo(self):
        # prueba que se puedan listar los tipos de procedimientos
        response = self.client.get('/api/citas/procedimientos-tipo/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_procedimiento_tipo(self):
        # prueba que se pueda crear un nuevo tipo de procedimiento
        data = {
            "nombre": "Cirugia menor",
            "especialidad": self.especialidad.id,
            "precio_base": 50000
        }
        response = self.client.post('/api/citas/procedimientos-tipo/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_agenda_sin_personal_id_falla(self):
        # prueba que la agenda devuelva error si no se manda el personal_id
        response = self.client.get('/api/citas/citas/agenda/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_agenda_con_personal_id(self):
        # prueba que la agenda responda bien cuando se manda un personal_id valido
        response = self.client.get(f'/api/citas/citas/agenda/?personal_id={self.medico.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_disponibilidad_sin_personal_id_falla(self):
        # prueba que la disponibilidad falle si no se manda el personal_id
        response = self.client.get('/api/citas/citas/disponibilidad/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_disponibilidad_con_personal_id(self):
        # prueba que la disponibilidad responda bien y devuelva los campos esperados
        response = self.client.get(f'/api/citas/citas/disponibilidad/?personal_id={self.medico.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("fechas_disponibles", response.data)
        self.assertIn("bloques_atencion", response.data)

    def test_cancelar_cita(self):
        # prueba que se pueda cancelar una cita que esta en estado reservada
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=7,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 2, 1),
            hora_cita=datetime.time(14, 0),
            estado='reservada'
        )
        response = self.client.patch(f'/api/citas/citas/{cita.id}/cancelar/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cita.refresh_from_db()
        self.assertEqual(cita.estado, 'cancelada')

    def test_cancelar_cita_ya_cancelada_falla(self):
        # prueba que intentar cancelar una cita ya cancelada devuelva error
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=8,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 2, 2),
            hora_cita=datetime.time(15, 0),
            estado='cancelada'
        )
        response = self.client.patch(f'/api/citas/citas/{cita.id}/cancelar/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_confirmar_paciente(self):
        # prueba que se pueda confirmar una cita en estado pendiente de confirmacion
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=9,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 2, 3),
            hora_cita=datetime.time(10, 0),
            estado='pendiente_confirmacion'
        )
        response = self.client.patch(f'/api/citas/citas/{cita.id}/confirmar_paciente/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cita.refresh_from_db()
        self.assertEqual(cita.estado, 'reservada')

    def test_confirmar_paciente_estado_incorrecto_falla(self):
        # prueba que confirmar una cita que no esta pendiente de confirmacion devuelva error
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=10,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 2, 4),
            hora_cita=datetime.time(10, 0),
            estado='reservada'
        )
        response = self.client.patch(f'/api/citas/citas/{cita.id}/confirmar_paciente/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rechazar_paciente(self):
        # prueba que se pueda rechazar una cita en estado pendiente de confirmacion
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=11,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 2, 5),
            hora_cita=datetime.time(11, 0),
            estado='pendiente_confirmacion'
        )
        response = self.client.patch(f'/api/citas/citas/{cita.id}/rechazar_paciente/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cita.refresh_from_db()
        self.assertEqual(cita.estado, 'cancelada')

    def test_rechazar_paciente_estado_incorrecto_falla(self):
        # prueba que rechazar una cita que no esta pendiente de confirmacion devuelva error
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=12,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 2, 6),
            hora_cita=datetime.time(11, 0),
            estado='reservada'
        )
        response = self.client.patch(f'/api/citas/citas/{cita.id}/rechazar_paciente/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_guardar_detalle_cita(self):
        # prueba que se puedan guardar observaciones en una cita activa
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=13,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 2, 7),
            hora_cita=datetime.time(16, 0),
            estado='reservada'
        )
        data = {"observaciones_medicas": "El paciente muestra buena evolucion"}
        response = self.client.patch(f'/api/citas/citas/{cita.id}/guardar_detalle/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cita.refresh_from_db()
        self.assertEqual(cita.observaciones_medicas, "El paciente muestra buena evolucion")

    def test_guardar_detalle_completa_cita(self):
        # prueba que pasar completar=true cambie el estado de la cita a completada
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=14,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 2, 8),
            hora_cita=datetime.time(9, 0),
            estado='reservada'
        )
        data = {"observaciones_medicas": "Consulta finalizada", "completar": True}
        response = self.client.patch(f'/api/citas/citas/{cita.id}/guardar_detalle/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cita.refresh_from_db()
        self.assertEqual(cita.estado, 'completada')

    def test_guardar_detalle_cita_completada_falla(self):
        # prueba que no se puedan guardar datos en una cita que ya esta completada
        cita = Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=15,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 2, 9),
            hora_cita=datetime.time(17, 0),
            estado='completada'
        )
        data = {"observaciones_medicas": "Intento de modificar"}
        response = self.client.patch(f'/api/citas/citas/{cita.id}/guardar_detalle/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_filter_citas_por_paciente(self):
        # prueba que se puedan filtrar las citas por paciente_id
        Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=42,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 3, 1),
            hora_cita=datetime.time(8, 0),
            estado='reservada'
        )
        response = self.client.get('/api/citas/citas/?paciente_id=42')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data
        resultados = data.get('results', data) if isinstance(data, dict) else data
        self.assertTrue(any(c['paciente_id'] == 42 for c in resultados))

    def test_filter_citas_por_personal(self):
        # prueba que se puedan filtrar las citas por personal_id
        Cita.objects.create(
            sucursal=self.sucursal,
            personal=self.medico,
            paciente_id=43,
            procedimiento_tipo=self.tipo_proc,
            fecha_cita=datetime.date(2027, 3, 2),
            hora_cita=datetime.time(9, 0),
            estado='reservada'
        )
        response = self.client.get(f'/api/citas/citas/?personal_id={self.medico.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_list_lista_espera(self):
        # prueba que se pueda listar las entradas de la lista de espera
        response = self.client.get('/api/citas/lista-espera/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_lista_espera(self):
        # prueba que se pueda agregar un paciente a la lista de espera
        data = {
            "paciente_id": 20,
            "especialidad": self.especialidad.id,
            "hora_inicio_pref": "08:00:00",
            "hora_fin_pref": "18:00:00",
            "dias_preferidos": "LUN,MIE,VIE"
        }
        response = self.client.post('/api/citas/lista-espera/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_contacto(self):
        # prueba que se pueda crear un mensaje de contacto
        data = {
            "nombre": "Maria Lopez",
            "email": "maria@example.com",
            "mensaje": "Necesito mas informacion sobre los servicios"
        }
        response = self.client.post('/api/citas/contactos/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_list_contactos(self):
        # prueba que se puedan listar los mensajes de contacto
        response = self.client.get('/api/citas/contactos/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_bloque_atencion(self):
        # prueba que se pueda crear un bloque de atencion para un medico
        data = {
            "personal": self.medico.id,
            "sucursal": self.sucursal.id,
            "especialidad": self.especialidad.id,
            "fecha": "2027-04-01",
            "hora_inicio": "09:00:00",
            "hora_fin": "10:00:00"
        }
        response = self.client.post('/api/citas/bloques-atencion/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
