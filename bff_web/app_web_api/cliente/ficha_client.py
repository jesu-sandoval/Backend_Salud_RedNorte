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