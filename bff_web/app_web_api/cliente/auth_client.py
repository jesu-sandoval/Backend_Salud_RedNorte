import httpx
import os
from dotenv import load_dotenv

load_dotenv() 
AUTH_SERVICE_URL = os.getenv("AUTH_SERVICE_URL")
DEFAULT_TIMEOUT = float(os.getenv("DEFAULT_TIMEOUT", 20.0))
LIST_TIMEOUT = float(os.getenv("LIST_TIMEOUT", 15.0))
REGISTRO_TIMEOUT = float(os.getenv("REGISTRO_TIMEOUT", 25.0))

async def get_user_data(usuario_id: int, token: str = None):
    #obtiene la informacion basica de un usuario
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            response = await client.get(f"{AUTH_SERVICE_URL}usuario/{usuario_id}/", headers=headers, timeout=LIST_TIMEOUT)
            if response.status_code == 200:
                return response.json()
            return None
        except httpx.RequestError as exc:
            print(f"Error de red al conectar con Auth: {exc}")
            return None

async def crear_usuario(datos_usuario: dict):
    async with httpx.AsyncClient() as client:
        try:
            #registra un nuevo usuario en ms-auth
            registro_url = f"{AUTH_SERVICE_URL}usuario/"
            response = await client.post(registro_url, json=datos_usuario, timeout=REGISTRO_TIMEOUT)
            if 200 <= response.status_code < 300:
                try:
                    return response.json()
                except:
                    return {"id": None, "mensaje": "Creado pero respuesta no es JSON"}
            else:
                return {
                    "error": response.text, 
                    "status_code": response.status_code,
                    "is_error_response": True
                }
        except Exception as exc:
            return {
                "error": f"Excepción de red ({type(exc).__name__}): {str(exc)}",
                "status_code": 500
            }

async def login_usuario(credentials: dict):
    async with httpx.AsyncClient() as client:
        try: 
            # Aseguramos que apunte a /api/auth/login/
            login_url = f"{AUTH_SERVICE_URL}login/"
            email_val = (credentials.get("email") or "").strip()
            # Enviamos ambos para máxima compatibilidad con SimpleJWT y backends custom
            payload = {
                "username": email_val,
                "email": email_val,
                "password": credentials.get("password")
            }
            #inicia sesion y obtiene el token jwt
            response = await client.post(login_url, json=payload, timeout=DEFAULT_TIMEOUT)
            if response.status_code == 200:
                return response.json()
            else:
                return {"error": "Credenciales inválidas o error de servidor", "status_code": response.status_code}
        except httpx.RequestError as exc:
            return {"error": str(exc)}