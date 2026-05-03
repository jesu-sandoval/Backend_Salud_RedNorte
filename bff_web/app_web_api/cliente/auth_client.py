import httpx
import os
from dotenv import load_dotenv

load_dotenv() 
AUTH_SERVICE_URL = os.getenv("AUTH_SERVICE_URL")

async def get_user_data(usuario_id: int, token: str = None):
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            response = await client.get(f"{AUTH_SERVICE_URL}{usuario_id}/", headers=headers, timeout=2.0)
            if response.status_code == 200:
                return response.json()
            return None
        except httpx.RequestError as exc:
            print(f"Error de red al conectar con Auth: {exc}")
            return None