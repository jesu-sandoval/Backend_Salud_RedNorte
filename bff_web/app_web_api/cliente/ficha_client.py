import httpx
import os
from dotenv import load_dotenv

load_dotenv()

#URL del microservicio de fichas
FICHA_SERVICE_URL = os.getenv("FICHA_SERVICE_URL")

async def get_ficha_data(usuario_id: int, token: str = None):
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            # Aseguramos que apunte a /api/ficha/ficha/
            ficha_url = f"{FICHA_SERVICE_URL}ficha/?usuario_id={usuario_id}"
            response = await client.get(ficha_url, headers=headers, timeout=2.0)
            
            if response.status_code == 200:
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
            # Aseguramos que apunte a /api/ficha/ficha/
            registro_url = f"{FICHA_SERVICE_URL}ficha/"
            response = await client.post(registro_url, json={"usuario_id": usuario_id}, timeout=3.0)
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
            ficha_list_url = f"{FICHA_SERVICE_URL}ficha/?usuario_id={usuario_id}"
            res_ficha = await client.get(ficha_list_url, headers=headers, timeout=2.0)
            if res_ficha.status_code != 200:
                return {"error": "Ficha no encontrada para actualizar"}
            data = res_ficha.json()
            ficha = data[0] if isinstance(data, list) and len(data) > 0 else data
            ficha_id = ficha.get("id")
            if not ficha_id:
                return {"error": "Ficha sin ID válido"} 
            enfermedades_actuales = ficha.get("enfermedades", [])
            enfermedades_final = list(set(enfermedades_actuales + nuevas_enfermedades))
            
            patch_url = f"{FICHA_SERVICE_URL}ficha/{ficha_id}/"
            res_patch = await client.patch(patch_url, json={"enfermedades": enfermedades_final}, headers=headers, timeout=3.0)
            if res_patch.status_code in [200, 204]:
                return res_patch.json()
            return {"error": res_patch.text, "status_code": res_patch.status_code}
        except Exception as exc:
            return {"error": str(exc)}