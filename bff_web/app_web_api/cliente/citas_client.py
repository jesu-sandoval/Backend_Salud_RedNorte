import httpx
import os
from dotenv import load_dotenv
load_dotenv()
CITAS_SERVICE_URL = os.getenv("CITAS_SERVICE_URL", "http://service_citas:8003/api/")

async def get_citas_paciente(paciente_id: int, token: str = None):
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            #buscamos citas filtrando por paciente_id
            response = await client.get(f"{CITAS_SERVICE_URL}citas/?paciente_id={paciente_id}", headers=headers, timeout=2.0)
            if response.status_code == 200:
                return response.json()
            return []
        except httpx.RequestError as exc:
            print(f"Error de conexión con ms_citas: {exc}")
            return []

async def get_agenda_medico(medico_id: int, token: str = None):
    """
    Obtiene la agenda diaria de un médico.
    """
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            response = await client.get(f"{CITAS_SERVICE_URL}citas/?personal_id={medico_id}", headers=headers, timeout=2.0)
            
            if response.status_code == 200:
                return response.json()
            return []
            
        except httpx.RequestError as exc:
            print(f"Error de conexión con ms_citas: {exc}")
            return []
async def cancelar_cita_admin(cita_id: int, token: str = None):
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            #llama al action 
            response = await client.patch(f"{CITAS_SERVICE_URL}citas/{cita_id}/cancelar/", headers=headers, timeout=5.0)
            if response.status_code == 200:
                return response.json()
            return {"error": f"Falló con status {response.status_code}"}
        except httpx.RequestError as exc:
            print(f"Error de conexión con ms_citas: {exc}")
            return {"error": "Servicio de citas no disponible"}
