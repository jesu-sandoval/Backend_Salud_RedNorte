import os
from dotenv import load_dotenv
from .utils import extract_results, call_service

load_dotenv()
FICHA_SERVICE_URL = os.getenv("FICHA_SERVICE_URL")
LIST_TIMEOUT = float(os.getenv("LIST_TIMEOUT", 15.0))

async def get_ficha_data(usuario_id: int, token: str = None):
    #busca datos medicos
    headers = {"Authorization": token} if token else {}
    res = await call_service("GET", f"{FICHA_SERVICE_URL}ficha/?usuario_id={usuario_id}", headers=headers, timeout=LIST_TIMEOUT)
    data = extract_results(res) if "error" not in res else None
    return data[0] if isinstance(data, list) and len(data) > 0 else data

async def crear_ficha(usuario_id: int):
    #crea ficha vacia
    return await call_service("POST", f"{FICHA_SERVICE_URL}ficha/", json={"usuario_id": usuario_id})

async def actualizar_ficha_enfermedades(usuario_id: int, nuevas_enfermedades: list, token: str):
    #busca y actualiza ficha
    headers = {"Authorization": token} if token else {}
    ficha = await get_ficha_data(usuario_id, token)
    
    if not ficha or "id" not in ficha:
        return {"error": "Ficha no encontrada"}
        
    enfermedades_final = list(set(ficha.get("enfermedades", []) + nuevas_enfermedades))
    return await call_service("PATCH", f"{FICHA_SERVICE_URL}ficha/{ficha['id']}/", json={"enfermedades": enfermedades_final}, headers=headers)