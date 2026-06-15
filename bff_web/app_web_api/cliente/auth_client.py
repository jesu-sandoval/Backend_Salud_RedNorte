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

async def get_usuarios(token: str = None):
    #lista usuarios en auth
    url = f"{AUTH_SERVICE_URL}usuario/"
    headers = {"Authorization": token} if token else {}
    return await call_service("GET", url, headers=headers)

async def crear_usuario_admin(datos_usuario: dict, token: str = None):
    #crea usuario administrador
    url = f"{AUTH_SERVICE_URL}usuario/"
    headers = {"Authorization": token} if token else {}
    return await call_service("POST", url, json=datos_usuario, headers=headers, timeout=REGISTRO_TIMEOUT)

async def actualizar_usuario(usuario_id: int, datos_usuario: dict, token: str = None, partial: bool = False):
    #actualiza usuario
    url = f"{AUTH_SERVICE_URL}usuario/{usuario_id}/"
    headers = {"Authorization": token} if token else {}
    method = "PATCH" if partial else "PUT"
    return await call_service(method, url, json=datos_usuario, headers=headers)

async def eliminar_usuario(usuario_id: int, token: str = None):
    #elimina usuario
    url = f"{AUTH_SERVICE_URL}usuario/{usuario_id}/"
    headers = {"Authorization": token} if token else {}
    return await call_service("DELETE", url, headers=headers)

async def solicitar_recuperacion(email: str):
    #solicita codigo de recuperacion
    url = f"{AUTH_SERVICE_URL}solicitar-recuperacion/"
    return await call_service("POST", url, json={"email": email})

async def verificar_codigo(email: str, codigo: str):
    #verifica codigo de recuperacion
    url = f"{AUTH_SERVICE_URL}verificar-codigo/"
    return await call_service("POST", url, json={"email": email, "codigo": codigo})

async def restablecer_contrasena(email: str, codigo: str, password: str):
    #restablece contrasena
    url = f"{AUTH_SERVICE_URL}restablecer-contrasena/"
    payload = {"email": email, "codigo": codigo, "password": password}
    return await call_service("POST", url, json=payload)