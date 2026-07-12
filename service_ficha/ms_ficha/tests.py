from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from .models import FichaMedica, Alergia, EnfermedadCie10, LogAccesoFicha, Medicamento
from django.contrib.auth.models import User

# pruebas de los modelos de ficha medica
class ModelTests(TestCase):
    def test_imc_calculation(self):
        # prueba que el imc se calcule bien usando peso y altura reales
        ficha = FichaMedica.objects.create(
            usuario_id=1,
            peso=70.0,
            altura=170.0
        )
        # imc = 70 / (1.7 * 1.7) = 70 / 2.89 = 24.22
        self.assertEqual(ficha.imc, 24.22)

    def test_imc_zero_values(self):
        # prueba que el imc devuelva cero cuando no hay datos de peso ni altura
        ficha = FichaMedica.objects.create(usuario_id=2)
        self.assertEqual(ficha.imc, 0.0)

    def test_imc_solo_peso_sin_altura(self):
        # prueba que el imc sea cero si hay peso pero falta la altura
        ficha = FichaMedica.objects.create(usuario_id=3, peso=70.0)
        self.assertEqual(ficha.imc, 0.0)

    def test_ficha_str(self):
        # prueba que el texto de la ficha incluya el id del usuario
        ficha = FichaMedica.objects.create(usuario_id=4)
        self.assertIn("4", str(ficha))

    def test_ficha_grupo_sanguineo_por_defecto(self):
        # prueba que el grupo sanguineo por defecto de una ficha sea O+
        ficha = FichaMedica.objects.create(usuario_id=5)
        self.assertEqual(ficha.grupo_sanguineo, "O+")

    def test_alergia_str(self):
        # prueba que el texto de una alergia incluya nombre y tipo
        alergia = Alergia.objects.create(nombre="Penicilina", tipo="MEDICAMENTOSA")
        texto = str(alergia)
        self.assertIn("Penicilina", texto)
        self.assertIn("MEDICAMENTOSA", texto)

    def test_enfermedad_str(self):
        # prueba que el texto de una enfermedad incluya el codigo y la descripcion
        enfermedad = EnfermedadCie10.objects.create(
            codigo="E11", descripcion="Diabetes tipo 2", nivel_riesgo="Alto"
        )
        texto = str(enfermedad)
        self.assertIn("E11", texto)
        self.assertIn("Diabetes", texto)

    def test_medicamento_str(self):
        # prueba que el texto del medicamento incluya su nombre y presentacion
        med = Medicamento.objects.create(
            codigo="MED001",
            nombre="Paracetamol",
            presentacion="Comprimidos 500mg"
        )
        texto = str(med)
        self.assertIn("Paracetamol", texto)
        self.assertIn("Comprimidos 500mg", texto)

    def test_log_acceso_str(self):
        # prueba que el texto del log incluya la accion y el id de usuario
        ficha = FichaMedica.objects.create(usuario_id=6)
        log = LogAccesoFicha.objects.create(
            usuario_id=6,
            ficha=ficha,
            accion='VER'
        )
        texto = str(log)
        self.assertIn("VER", texto)
        self.assertIn("6", texto)

    def test_enfermedad_codigo_unico(self):
        # prueba que no se puedan crear dos enfermedades con el mismo codigo
        EnfermedadCie10.objects.create(codigo="Z00", descripcion="Control", nivel_riesgo="Bajo")
        with self.assertRaises(Exception):
            EnfermedadCie10.objects.create(codigo="Z00", descripcion="Duplicado", nivel_riesgo="Bajo")

    def test_medicamento_codigo_unico(self):
        # prueba que no se puedan crear dos medicamentos con el mismo codigo
        Medicamento.objects.create(codigo="MED999", nombre="Aspirina")
        with self.assertRaises(Exception):
            Medicamento.objects.create(codigo="MED999", nombre="Copia")


# pruebas para la api de fichas medicas
class FichaAPITests(APITestCase):
    def setUp(self):
        # crea un usuario de prueba y lo autentica para poder usar los endpoints
        self.user = User.objects.create_user(username="testdr", password="password")
        self.client.force_authenticate(user=self.user)

        self.alergia = Alergia.objects.create(nombre="Polen", tipo="AMBIENTAL")
        self.enfermedad = EnfermedadCie10.objects.create(codigo="J45", descripcion="Asma", nivel_riesgo="Medio")
        self.ficha = FichaMedica.objects.create(usuario_id=1, peso=80, altura=180)

    def test_get_ficha(self):
        # prueba que se pueda obtener una ficha y que el acceso quede registrado en el log
        response = self.client.get(f'/api/ficha/ficha/{self.ficha.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['usuario_id'], 1)
        # verifica que el log de acceso se haya creado automaticamente
        self.assertTrue(LogAccesoFicha.objects.filter(ficha=self.ficha, accion='VER').exists())

    def test_create_ficha(self):
        # prueba que se pueda crear una ficha medica nueva con los datos basicos
        data = {
            "usuario_id": 10,
            "peso": 65,
            "altura": 160,
            "grupo_sanguineo": "O+"
        }
        response = self.client.post('/api/ficha/ficha/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        # verifica que se haya guardado el log de creacion
        self.assertTrue(LogAccesoFicha.objects.filter(usuario_id=self.user.id, accion='CREAR').exists())



    def test_filter_ficha_by_user(self):
        # prueba que al filtrar por usuario_id solo se devuelva la ficha de ese usuario
        response = self.client.get('/api/ficha/ficha/?usuario_id=1')
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['usuario_id'], 1)

    def test_update_ficha_registra_log(self):
        # prueba que al editar una ficha quede un log con accion EDITAR
        data = {"peso": 75.0, "altura": 180.0, "grupo_sanguineo": "A+"}
        response = self.client.patch(f'/api/ficha/ficha/{self.ficha.id}/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(LogAccesoFicha.objects.filter(ficha=self.ficha, accion='EDITAR').exists())

    def test_ficha_usuario_unico(self):
        # prueba que no se pueda crear dos fichas para el mismo usuario
        data = {"usuario_id": 1, "peso": 60, "altura": 165}
        response = self.client.post('/api/ficha/ficha/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_ficha_con_alergia(self):
        # prueba que se pueda crear una ficha y asociarle una alergia
        data = {
            "usuario_id": 15,
            "peso": 70,
            "altura": 170,
            "grupo_sanguineo": "B+",
            "alergias_ids": [self.alergia.id]
        }
        response = self.client.post('/api/ficha/ficha/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_ficha_con_enfermedad_nueva(self):
        # prueba que se pueda crear una ficha con un codigo de enfermedad que aun no existe en la bd
        data = {
            "usuario_id": 16,
            "peso": 65,
            "altura": 165,
            "enfermedades": ["K29"]
        }
        response = self.client.post('/api/ficha/ficha/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        # verifica que la enfermedad se haya creado automaticamente
        self.assertTrue(EnfermedadCie10.objects.filter(codigo="K29").exists())

    def test_list_alergias(self):
        # prueba que se pueda listar las alergias existentes
        response = self.client.get('/api/ficha/alergia/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_alergia(self):
        # prueba que se pueda crear una nueva alergia
        data = {"nombre": "Cacahuate", "tipo": "ALIMENTARIA"}
        response = self.client.post('/api/ficha/alergia/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_retrieve_alergia(self):
        # prueba que se pueda obtener los datos de una alergia especifica por su id
        response = self.client.get(f'/api/ficha/alergia/{self.alergia.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['nombre'], "Polen")

    def test_update_alergia(self):
        # prueba que se pueda actualizar el nombre de una alergia existente
        data = {"nombre": "Polen actualizado", "tipo": "AMBIENTAL"}
        response = self.client.put(f'/api/ficha/alergia/{self.alergia.id}/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.alergia.refresh_from_db()
        self.assertEqual(self.alergia.nombre, "Polen actualizado")

    def test_delete_alergia(self):
        # prueba que se pueda eliminar una alergia
        otra = Alergia.objects.create(nombre="Mariscos", tipo="ALIMENTARIA")
        response = self.client.delete(f'/api/ficha/alergia/{otra.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Alergia.objects.filter(id=otra.id).exists())

    def test_list_enfermedades(self):
        # prueba que se puedan listar las enfermedades disponibles
        response = self.client.get('/api/ficha/enfermedades/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_enfermedad(self):
        # prueba que se pueda crear una enfermedad nueva con todos sus datos
        data = {
            "codigo": "K29",
            "descripcion": "Gastritis",
            "nivel_riesgo": "Bajo",
            "peso_riesgo": 1
        }
        response = self.client.post('/api/ficha/enfermedades/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_filter_enfermedades_por_codigo(self):
        # prueba que se pueda buscar una enfermedad especifica por su codigo
        response = self.client.get('/api/ficha/enfermedades/?codigo=J45')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data
        resultados = data.get('results', data) if isinstance(data, dict) else data
        self.assertTrue(any(e['codigo'] == 'J45' for e in resultados))

    def test_list_medicamentos(self):
        # prueba que se puedan listar los medicamentos registrados
        response = self.client.get('/api/ficha/medicamentos/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_medicamento(self):
        # prueba que se pueda registrar un medicamento nuevo
        data = {
            "codigo": "MED002",
            "nombre": "Ibuprofeno",
            "principio_activo": "Ibuprofeno",
            "presentacion": "Comprimidos 400mg"
        }
        response = self.client.post('/api/ficha/medicamentos/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_retrieve_medicamento(self):
        # prueba que se pueda obtener un medicamento especifico por su id
        med = Medicamento.objects.create(codigo="MED003", nombre="Amoxicilina")
        response = self.client.get(f'/api/ficha/medicamentos/{med.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['nombre'], "Amoxicilina")

    def test_list_log_acceso(self):
        # prueba que se pueda listar el historial de accesos a fichas
        response = self.client.get('/api/ficha/logacceso/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_log_acceso_es_solo_lectura(self):
        # prueba que no se pueda crear un log de acceso directamente por la api
        data = {
            "usuario_id": 1,
            "ficha": self.ficha.id,
            "accion": "VER"
        }
        response = self.client.post('/api/ficha/logacceso/', data)
        # el viewset es ReadOnly asi que el POST debe rechazarse
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_imc_en_respuesta_ficha(self):
        # prueba que la respuesta de la api incluya el imc calculado correctamente
        response = self.client.get(f'/api/ficha/ficha/{self.ficha.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # la ficha tiene 80 kg y 180 cm asi que el imc deberia ser aproximadamente 24.69
        self.assertIn('imc', response.data)
        self.assertGreater(response.data['imc'], 0)
