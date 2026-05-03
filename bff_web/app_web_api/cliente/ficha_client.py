import httpx
import os
from dotenv import load_dotenv

load_dotenv()

# Extraemos la URL del microservicio de fichas
FICHA_SERVICE_URL = os.getenv("FICHA_SERVICE_URL")

async def get_ficha_data(usuario_id: int):
    """
    Obtiene la ficha médica del paciente.
    """
    async with httpx.AsyncClient() as client:
        try:
            # Ojo aquí: Ajusta la URL según cómo la hayas definido en ms_ficha
            # Asumo que tienes una ruta para buscar la ficha por el usuario_id
            response = await client.get(f"{FICHA_SERVICE_URL}?usuario_id={usuario_id}", timeout=2.0)
            
            if response.status_code == 200:
                # DRF usualmente devuelve una lista si filtras, tomamos el primer elemento
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    return data[0]
                return data # Si devuelve un objeto directo
            return None
            
        except httpx.RequestError as exc:
            print(f"Error de red al conectar con Ficha Médica: {exc}")
            return None