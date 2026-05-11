import httpx
import os
from dotenv import load_dotenv

load_dotenv()
from .utils import extract_results

#URL del microservicio de fichas
FICHA_SERVICE_URL = os.getenv("FICHA_SERVICE_URL")
DEFAULT_TIMEOUT = float(os.getenv("DEFAULT_TIMEOUT", 20.0))
LIST_TIMEOUT = float(os.getenv("LIST_TIMEOUT", 15.0))

async def get_ficha_data(usuario_id: int, token: str = None):
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            #obtiene los datos medicos del paciente
            ficha_url = f"{FICHA_SERVICE_URL}ficha/?usuario_id={usuario_id}"
            response = await client.get(ficha_url, headers=headers, timeout=LIST_TIMEOUT)
            
            if response.status_code == 200:
                data = extract_results(response.json())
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
            #crea una nueva ficha medica vacia
            registro_url = f"{FICHA_SERVICE_URL}ficha/"
            response = await client.post(registro_url, json={"usuario_id": usuario_id}, timeout=DEFAULT_TIMEOUT)
            if response.status_code == 201:
                return response.json()
            else:
                return {"error": response.text, "status_code": response.status_code}
        except httpx.RequestError as exc:
            return {"error": str(exc)}

async def actualizar_ficha_enfermedades(usuario_id: int, nuevas_enfermedades: list, token: str):
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            #busca la ficha y la actualiza con nuevas enfermedades
            ficha_list_url = f"{FICHA_SERVICE_URL}ficha/?usuario_id={usuario_id}"
            res_ficha = await client.get(ficha_list_url, headers=headers, timeout=LIST_TIMEOUT)
            if res_ficha.status_code != 200:
                return {"error": "Ficha no encontrada para actualizar"}
            data = extract_results(res_ficha.json())
            ficha = data[0] if isinstance(data, list) and len(data) > 0 else data
            ficha_id = ficha.get("id")
            if not ficha_id:
                return {"error": "Ficha sin ID válido"} 
            enfermedades_actuales = ficha.get("enfermedades", [])
            enfermedades_final = list(set(enfermedades_actuales + nuevas_enfermedades))
            
            #guarda los cambios en el servidor
            patch_url = f"{FICHA_SERVICE_URL}ficha/{ficha_id}/"
            res_patch = await client.patch(patch_url, json={"enfermedades": enfermedades_final}, headers=headers, timeout=DEFAULT_TIMEOUT)
            if res_patch.status_code in [200, 204]:
                return res_patch.json()
            return {"error": res_patch.text, "status_code": res_patch.status_code}
        except Exception as exc:
            return {"error": str(exc)}