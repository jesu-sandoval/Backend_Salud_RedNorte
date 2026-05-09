import httpx
import os
from dotenv import load_dotenv

load_dotenv()

#URL del microservicio de fichas
FICHA_SERVICE_URL = os.getenv("FICHA_SERVICE_URL")

async def get_ficha_data(usuario_id: int, token: str = None):
    """
    Obtiene la ficha médica del paciente.
    """
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            #ajusta la URL
            response = await client.get(f"{FICHA_SERVICE_URL}?usuario_id={usuario_id}", headers=headers, timeout=2.0)
            
            if response.status_code == 200:
                #DRF usualmente devuelve una lista si filtras   
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    return data[0]
                return data  
            return None
            
        except httpx.RequestError as exc:
            print(f"Error de red al conectar con Ficha Médica: {exc}")
            return None

async def crear_ficha(usuario_id: int):
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(FICHA_SERVICE_URL, json={"usuario_id": usuario_id}, timeout=3.0)
            if response.status_code == 201:
                return response.json()
            else:
                return {"error": response.text, "status_code": response.status_code}
        except httpx.RequestError as exc:
            return {"error": str(exc)}