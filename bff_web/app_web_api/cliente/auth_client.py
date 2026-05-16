import os
from dotenv import load_dotenv
from .utils import call_service

load_dotenv() 
AUTH_SERVICE_URL = os.getenv("AUTH_SERVICE_URL")
DEFAULT_TIMEOUT = float(os.getenv("DEFAULT_TIMEOUT", 20.0))
REGISTRO_TIMEOUT = float(os.getenv("REGISTRO_TIMEOUT", 25.0))

async def get_user_data(usuario_id: int, token: str = None):
    #busca datos de usuario
    url = f"{AUTH_SERVICE_URL}usuario/{usuario_id}/"
    headers = {"Authorization": token} if token else {}
    res = await call_service("GET", url, headers=headers)
    return res if "error" not in res else None

async def crear_usuario(datos_usuario: dict):
    #crea usuario en auth
    url = f"{AUTH_SERVICE_URL}usuario/"
    return await call_service("POST", url, json=datos_usuario, timeout=REGISTRO_TIMEOUT)

async def login_usuario(credentials: dict):
    #login y genera token
    url = f"{AUTH_SERVICE_URL}login/"
    email_val = (credentials.get("email") or "").strip()
    payload = {
        "username": email_val,
        "email": email_val,
        "password": credentials.get("password")
    }
    return await call_service("POST", url, json=payload, timeout=DEFAULT_TIMEOUT)