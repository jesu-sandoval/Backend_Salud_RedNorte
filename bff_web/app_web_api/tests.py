from django.test import AsyncClient, TestCase
from unittest.mock import patch, AsyncMock

# Pruebas para el BFF
# Se utilizan pruebas asíncronas para validar la orquestación entre microservicios
class BFFAPITests(TestCase):
    def setUp(self):
        # Usamos AsyncClient para probar los endpoints asíncronos de Ninja API
        self.client = AsyncClient()

    @patch('app_web_api.api.auth_client.login_usuario', new_callable=AsyncMock)
    async def test_login_bff(self, mock_login):
        # Prueba el flujo de login en el BFF, simulando la respuesta del microservicio de Auth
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
        # Verifica que se establezca la cookie de sesión HttpOnly
        self.assertIn("access_token", response.cookies)

    @patch('app_web_api.api.citas_client.get_disponibilidad', new_callable=AsyncMock)
    async def test_consultar_disponibilidad(self, mock_disp):
        # Prueba la consulta de disponibilidad de médicos, simulando respuesta del microservicio de Citas
        mock_disp.return_value = {
            "fechas_disponibles": ["2026-06-01"],
            "bloques_atencion": []
        }
        
        response = await self.client.get("/api/v1/citas/disponibilidad?personal_id=1")
        self.assertEqual(response.status_code, 200)
        self.assertIn("fechas_disponibles", response.json())
        self.assertEqual(response.json()["fechas_disponibles"][0], "2026-06-01")
