import httpx
import os
from dotenv import load_dotenv

load_dotenv() 
AUTH_SERVICE_URL = os.getenv("AUTH_SERVICE_URL")

async def get_user_data(usuario_id: int, token: str = None):
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            response = await client.get(f"{AUTH_SERVICE_URL}usuario/{usuario_id}/", headers=headers, timeout=2.0)
            if response.status_code == 200:
                return response.json()
            return None
        except httpx.RequestError as exc:
            print(f"Error de red al conectar con Auth: {exc}")
            return None

async def crear_usuario(datos_usuario: dict):
    async with httpx.AsyncClient() as client:
        try:
            # Aseguramos que apunte a /api/auth/usuario/
            registro_url = f"{AUTH_SERVICE_URL}usuario/"
            response = await client.post(registro_url, json=datos_usuario, timeout=3.0)
            if response.status_code == 201:
                return response.json()
            else:
                return {"error": response.text, "status_code": response.status_code}
        except httpx.RequestError as exc:
            return {"error": str(exc)}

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
            response = await client.post(login_url, json=payload, timeout=3.0)
            if response.status_code == 200:
                return response.json()
            else:
                return {"error": "Credenciales inválidas o error de servidor", "status_code": response.status_code}
        except httpx.RequestError as exc:
            return {"error": str(exc)}