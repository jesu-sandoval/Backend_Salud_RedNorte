import os
import asyncio
import httpx
from dotenv import load_dotenv
from .utils import extract_results, call_service



load_dotenv()
CITAS_SERVICE_URL = os.getenv("CITAS_SERVICE_URL")
DEFAULT_TIMEOUT = float(os.getenv("DEFAULT_TIMEOUT", 20.0))
LIST_TIMEOUT = float(os.getenv("LIST_TIMEOUT", 15.0))

async def get_citas_paciente(paciente_id: int, token: str = None):
    #busca citas de paciente
    url = f"{CITAS_SERVICE_URL}citas/?paciente_id={paciente_id}"
    headers = {"Authorization": token} if token else {}
    res = await call_service("GET", url, headers=headers, timeout=LIST_TIMEOUT)
    return extract_results(res) if isinstance(res, list) or "error" not in res else []





async def get_agenda_medico(medico_id: int, token: str = None):
    #busca agenda de medico
    headers = {"Authorization": token} if token else {}
    personal_res = await call_service("GET", f"{CITAS_SERVICE_URL}personal-clinico/?usuario_id={medico_id}", headers=headers, timeout=LIST_TIMEOUT)
    
    perfiles = extract_results(personal_res) if "error" not in personal_res else []
    perfiles_usuario = [p for p in perfiles if p.get('usuario_id') == medico_id]
    
    if not perfiles_usuario: return []
    
    #busca citas por perfil en paralelo
    tasks = [call_service("GET", f"{CITAS_SERVICE_URL}citas/agenda/?personal_id={p.get('id')}", timeout=LIST_TIMEOUT) for p in perfiles_usuario]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    todas_las_citas = []
    for r in results:
        if not isinstance(r, Exception) and "error" not in r:
            todas_las_citas.extend(extract_results(r))
    return todas_las_citas

async def cancelar_cita_admin(cita_id: int, token: str = None):
    #cancela cita
    url = f"{CITAS_SERVICE_URL}citas/{cita_id}/cancelar/"
    headers = {"Authorization": token} if token else {}
    return await call_service("PATCH", url, headers=headers, timeout=5.0)

async def get_catalogos():
    #busca todos los catalogos en paralelo
    endpoints = ["sucursales/", "especialidades/", "personal-clinico/", "procedimientos-tipo/"]
    tasks = [call_service("GET", f"{CITAS_SERVICE_URL}{e}", timeout=LIST_TIMEOUT) for e in endpoints]
    res = await asyncio.gather(*tasks, return_exceptions=True)
    
    def parse(r): return extract_results(r) if not isinstance(r, Exception) and "error" not in r else []
    
    return {
        "sucursales": parse(res[0]),
        "especialidades": parse(res[1]),
        "medicos": parse(res[2]),
        "procedimientos": parse(res[3])
    }

async def get_disponibilidad(personal_id: int):
    #busca horas libres
    return await call_service("GET", f"{CITAS_SERVICE_URL}citas/disponibilidad/?personal_id={personal_id}")

async def reservar_cita(datos_cita: dict, token: str):
    #guarda reserva
    headers = {"Authorization": token} if token else {}
    return await call_service("POST", f"{CITAS_SERVICE_URL}citas/", json=datos_cita, headers=headers)

async def unirse_lista_espera(datos_espera: dict, token: str):
    #anota en lista espera
    headers = {"Authorization": token} if token else {}
    return await call_service("POST", f"{CITAS_SERVICE_URL}lista-espera/", json=datos_espera, headers=headers)

async def atender_cita(cita_id: int, observaciones: str, receta: list, token: str, completar: bool = True):
    #finaliza cita y guarda datos
    headers = {"Authorization": token} if token else {}
    payload = {"observaciones_medicas": observaciones, "receta_digital": receta, "completar": completar}
    return await call_service("PATCH", f"{CITAS_SERVICE_URL}citas/{cita_id}/guardar_detalle/", json=payload, headers=headers)


async def get_todas_las_citas(token: str = None):
    #obtiene todas las citas del microservicio
    headers = {"Authorization": token} if token else {}
    url = f"{CITAS_SERVICE_URL}citas/"
    return await call_service("GET", url, headers=headers, timeout=LIST_TIMEOUT)




async def crear_bloque_atencion(datos_bloque: dict, token: str = None):
    #crear bloque de atencion manual
    headers = {"Authorization": token} if token else {}
    return await call_service("POST", f"{CITAS_SERVICE_URL}bloques-atencion/", json=datos_bloque, headers=headers)

async def confirmar_cita_paciente(cita_id: int, token: str):
    # confirma cita asignada
    headers = {"Authorization": token} if token else {}
    return await call_service("PATCH", f"{CITAS_SERVICE_URL}citas/{cita_id}/confirmar_paciente/", headers=headers)

async def rechazar_cita_paciente(cita_id: int, token: str):
    # rechaza cita asignada
    headers = {"Authorization": token} if token else {}
    return await call_service("PATCH", f"{CITAS_SERVICE_URL}citas/{cita_id}/rechazar_paciente/", headers=headers)

