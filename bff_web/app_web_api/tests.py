from django.test import AsyncClient, TestCase
from unittest.mock import patch, AsyncMock
from app_web_api.api import format_rut_chileno
from app_web_api.cliente.utils import extract_results

# pruebas para las funciones de utilidad del bff
class UtilsTests(TestCase):
    def test_extract_results_con_paginacion(self):
        # prueba que extract_results devuelva la lista interna cuando los datos vienen paginados
        data = {"count": 2, "results": [{"id": 1}, {"id": 2}]}
        resultado = extract_results(data)
        self.assertEqual(resultado, [{"id": 1}, {"id": 2}])

    def test_extract_results_sin_paginacion(self):
        # prueba que si los datos ya son una lista se devuelvan tal cual sin cambios
        data = [{"id": 1}, {"id": 2}]
        resultado = extract_results(data)
        self.assertEqual(resultado, data)

    def test_extract_results_dict_sin_key_results(self):
        # prueba que si el dict no tiene la clave results se devuelva el dict entero
        data = {"id": 1, "nombre": "test"}
        resultado = extract_results(data)
        self.assertEqual(resultado, data)

    def test_format_rut_chileno_con_dv_separado(self):
        # prueba que el rut se formatee con puntos y guion cuando el dv llega por separado
        resultado = format_rut_chileno("12345678", "9")
        self.assertIn("12.345.678", resultado)
        self.assertIn("-9", resultado)

    def test_format_rut_chileno_vacio(self):
        # prueba que un rut vacio devuelva una cadena vacia
        resultado = format_rut_chileno("")
        self.assertEqual(resultado, "")

    def test_format_rut_chileno_none(self):
        # prueba que un rut nulo devuelva una cadena vacia
        resultado = format_rut_chileno(None)
        self.assertEqual(resultado, "")

    def test_format_rut_chileno_con_guion(self):
        # prueba que el rut se parsee bien cuando viene con el guion incluido
        resultado = format_rut_chileno("12345678-9")
        self.assertIn("-9", resultado)

    def test_format_rut_chileno_dv_k(self):
        # prueba que el dv en formato K se muestre en mayuscula
        resultado = format_rut_chileno("12345678", "k")
        self.assertIn("-K", resultado)


# pruebas para los endpoints del bff
class BFFAPITests(TestCase):
    def setUp(self):
        # prepara el cliente asincrono para poder hacer peticiones a los endpoints del bff
        self.client = AsyncClient()

    @patch('app_web_api.api.auth_client.login_usuario', new_callable=AsyncMock)
    async def test_login_bff(self, mock_login):
        # prueba que el login del bff devuelva una cookie cuando el servicio de auth responde bien
        mock_login.return_value = {
            "access": "fake-access-token",
            "refresh": "fake-refresh-token"
        }

        response = await self.client.post(
            "/api/v1/auth/login",
            data='{"email": "test@example.com", "password": "password"}',
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["mensaje"], "Login exitoso")
        # verifica que la cookie de sesion quede guardada como httponly
        self.assertIn("access_token", response.cookies)

    @patch('app_web_api.api.auth_client.login_usuario', new_callable=AsyncMock)
    async def test_login_bff_falla_con_credenciales_incorrectas(self, mock_login):
        # prueba que el login devuelva 401 cuando el servicio dice que las credenciales son malas
        mock_login.return_value = {"error": "Credenciales invalidas"}

        response = await self.client.post(
            "/api/v1/auth/login",
            data='{"email": "mal@example.com", "password": "incorrecto"}',
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 401)

    @patch('app_web_api.api.citas_client.get_disponibilidad', new_callable=AsyncMock)
    async def test_consultar_disponibilidad(self, mock_disp):
        # prueba que se devuelvan las fechas disponibles cuando el servicio responde bien
        mock_disp.return_value = {
            "fechas_disponibles": ["2026-06-01"],
            "bloques_atencion": []
        }

        response = await self.client.get("/api/v1/citas/disponibilidad?personal_id=1")
        self.assertEqual(response.status_code, 200)
        self.assertIn("fechas_disponibles", response.json())
        self.assertEqual(response.json()["fechas_disponibles"][0], "2026-06-01")

    @patch('app_web_api.api.auth_client.solicitar_recuperacion', new_callable=AsyncMock)
    async def test_solicitar_recuperacion_bff(self, mock_recuperacion):
        # prueba que la solicitud de recuperacion de contrasena funcione y confirme el envio
        mock_recuperacion.return_value = {"codigo": "123456"}

        response = await self.client.post(
            "/api/v1/auth/solicitar-recuperacion",
            data='{"email": "test@example.com"}',
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("mensaje", response.json())

    @patch('app_web_api.api.auth_client.solicitar_recuperacion', new_callable=AsyncMock)
    async def test_solicitar_recuperacion_bff_email_no_existe(self, mock_recuperacion):
        # prueba que el bff reenvie el error cuando el email no existe en el sistema
        mock_recuperacion.return_value = {"error": "No existe usuario", "status_code": 404}

        response = await self.client.post(
            "/api/v1/auth/solicitar-recuperacion",
            data='{"email": "noexiste@example.com"}',
            content_type="application/json"
        )
        self.assertIn(response.status_code, [400, 404])

    @patch('app_web_api.api.auth_client.verificar_codigo', new_callable=AsyncMock)
    async def test_verificar_codigo_bff(self, mock_verificar):
        # prueba que la verificacion de codigo funcione cuando el codigo es correcto
        mock_verificar.return_value = {"mensaje": "Codigo verificado con exito"}

        response = await self.client.post(
            "/api/v1/auth/verificar-codigo",
            data='{"email": "test@example.com", "codigo": "123456"}',
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("mensaje", response.json())

    @patch('app_web_api.api.auth_client.verificar_codigo', new_callable=AsyncMock)
    async def test_verificar_codigo_bff_falla(self, mock_verificar):
        # prueba que el bff devuelva error cuando el codigo es invalido o expirado
        mock_verificar.return_value = {"error": "Codigo invalido o expirado", "status_code": 400}

        response = await self.client.post(
            "/api/v1/auth/verificar-codigo",
            data='{"email": "test@example.com", "codigo": "000000"}',
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)

    @patch('app_web_api.api.auth_client.restablecer_contrasena', new_callable=AsyncMock)
    async def test_restablecer_contrasena_bff(self, mock_restablecer):
        # prueba que se pueda restablecer la contrasena desde el bff cuando el codigo es valido
        mock_restablecer.return_value = {"mensaje": "Contrasena restablecida con exito"}

        response = await self.client.post(
            "/api/v1/auth/restablecer-contrasena",
            data='{"email": "test@example.com", "codigo": "123456", "password": "nuevaPass123"}',
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)

    @patch('app_web_api.api.auth_client.restablecer_contrasena', new_callable=AsyncMock)
    async def test_restablecer_contrasena_bff_falla(self, mock_restablecer):
        # prueba que el bff devuelva error si el codigo de restablecer es incorrecto
        mock_restablecer.return_value = {"error": "Codigo invalido", "status_code": 400}

        response = await self.client.post(
            "/api/v1/auth/restablecer-contrasena",
            data='{"email": "test@example.com", "codigo": "000000", "password": "nuevaPass123"}',
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)

    @patch('app_web_api.api.citas_client.reservar_cita', new_callable=AsyncMock)
    @patch('app_web_api.api.citas_client.get_catalogos', new_callable=AsyncMock)
    async def test_reservar_cita_bff(self, mock_catalogos, mock_reservar):
        # prueba que se pueda reservar una cita desde el bff cuando el servicio responde bien
        mock_reservar.return_value = {
            "id": 1,
            "estado": "reservada",
            "fecha_cita": "2027-01-15",
            "hora_cita": "11:00:00",
            "paciente_id": 5
        }
        mock_catalogos.return_value = {
            "sucursales": [],
            "procedimientos": [],
            "especialidades": [],
            "medicos": []
        }

        payload = '{"paciente_id": 5, "personal": 1, "procedimiento_tipo": 1, "sucursal": 1, "fecha_cita": "2027-01-15", "hora_cita": "11:00:00"}'
        response = await self.client.post(
            "/api/v1/citas/reservar",
            data=payload,
            content_type="application/json"
        )
        self.assertIn(response.status_code, [200, 201])

    @patch('app_web_api.api.auth_client.crear_usuario', new_callable=AsyncMock)
    @patch('app_web_api.api.auth_client.login_usuario', new_callable=AsyncMock)
    @patch('app_web_api.api.ficha_client.crear_ficha', new_callable=AsyncMock)
    async def test_registro_bff(self, mock_ficha, mock_login, mock_crear):
        # prueba que el registro de un paciente nuevo funcione y devuelva la respuesta correcta
        mock_crear.return_value = {"id": 99, "email": "nuevo@example.com"}
        mock_login.return_value = {"access": "tok_access", "refresh": "tok_refresh"}
        mock_ficha.return_value = {"id": 1}

        payload = '{"username": "nuevopaciente", "password": "Pass123!", "first_name": "Juan", "last_name": "Lopez", "email": "nuevo@example.com", "rut": "12312312"}'
        response = await self.client.post(
            "/api/v1/auth/registro",
            data=payload,
            content_type="application/json"
        )
        self.assertIn(response.status_code, [200, 201])

    @patch('app_web_api.api.auth_client.crear_usuario', new_callable=AsyncMock)
    async def test_registro_bff_falla_usuario_duplicado(self, mock_crear):
        # prueba que el registro devuelva error cuando el usuario ya existe en el sistema
        mock_crear.return_value = {"error": "already exists", "status_code": 400}

        payload = '{"username": "repetido", "password": "Pass123!", "email": "dup@example.com", "rut": "99999999"}'
        response = await self.client.post(
            "/api/v1/auth/registro",
            data=payload,
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)

    @patch('app_web_api.api.citas_client.get_catalogos', new_callable=AsyncMock)
    async def test_catalogos_bff(self, mock_catalogos):
        # prueba que el endpoint de catalogos devuelva los datos del servicio de citas
        mock_catalogos.return_value = {
            "sucursales": [{"id": 1, "nombre": "Central"}],
            "procedimientos": [],
            "especialidades": [],
            "medicos": []
        }

        response = await self.client.get("/api/v1/catalogos")
        self.assertEqual(response.status_code, 200)
