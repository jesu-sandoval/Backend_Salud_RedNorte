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

async def actualizar_ficha_enfermedades(usuario_id: int, nuevas_enfermedades: list, token: str):
    #agregar nuevas enfermedades y alergias a la ficha medica
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            res_ficha = await client.get(f"{FICHA_SERVICE_URL}?usuario_id={usuario_id}", headers=headers, timeout=2.0)
            if res_ficha.status_code != 200:
                return {"error": "Ficha no encontrada para actualizar"}
            data = res_ficha.json()
            ficha = data[0] if isinstance(data, list) and len(data) > 0 else data
            ficha_id = ficha.get("id")
            if not ficha_id:
                return {"error": "Ficha sin ID válido"} 
            enfermedades_actuales = ficha.get("enfermedades", [])
            enfermedades_final = list(set(enfermedades_actuales + nuevas_enfermedades))
            res_patch = await client.patch(f"{FICHA_SERVICE_URL}{ficha_id}/", json={"enfermedades": enfermedades_final}, headers=headers, timeout=3.0)
            if res_patch.status_code in [200, 204]:
                return res_patch.json()
            return {"error": res_patch.text, "status_code": res_patch.status_code}
            
        except Exception as exc:
            return {"error": str(exc)}