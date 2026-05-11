import httpx
import os
from dotenv import load_dotenv
#carga configuracion desde el env
load_dotenv()
from .utils import extract_results
CITAS_SERVICE_URL = os.getenv("CITAS_SERVICE_URL", "http://service-citas:8003/api/citas/")
DEFAULT_TIMEOUT = float(os.getenv("DEFAULT_TIMEOUT", 20.0))
LIST_TIMEOUT = float(os.getenv("LIST_TIMEOUT", 15.0))

async def get_citas_paciente(paciente_id: int, token: str = None):
    #obtiene las citas de un paciente especifico
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            response = await client.get(f"{CITAS_SERVICE_URL}citas/?paciente_id={paciente_id}", headers=headers, timeout=LIST_TIMEOUT)
            if response.status_code == 200:
                return extract_results(response.json())
            return []
        except httpx.RequestError as exc:
            print(f"Error de conexión con ms_citas: {exc}")
            return []

async def get_agenda_medico(medico_id: int, token: str = None):
    """
    Obtiene la agenda consolidada de un médico. 
    Busca todos los perfiles clínicos (PersonalClinico) asociados al ID de usuario
    y retorna las citas de todos ellos.
    """
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            
            #obtiene los perfiles clinicos del medico
            personal_res = await client.get(f"{CITAS_SERVICE_URL}personal-clinico/?usuario_id={medico_id}", timeout=LIST_TIMEOUT)
            if personal_res.status_code != 200:
                print(f"Error obteniendo perfiles: {personal_res.status_code}")
                return []
            
            perfiles = extract_results(personal_res.json())
            
            # Si el servicio no soporta filtrado por usuario_id, lo filtramos manualmente
            perfiles_usuario = [p for p in perfiles if p.get('usuario_id') == medico_id]
            
            if not perfiles_usuario:
                return []
            
            # 2. Obtener citas para cada perfil usando el endpoint sin auth
            todas_las_citas = []
            for perfil in perfiles_usuario:
                p_id = perfil.get('id')
                citas_res = await client.get(f"{CITAS_SERVICE_URL}citas/agenda/?personal_id={p_id}", timeout=LIST_TIMEOUT)
                if citas_res.status_code == 200:
                    todas_las_citas.extend(extract_results(citas_res.json()))
            
            return todas_las_citas
        except httpx.RequestError as exc:
            print(f"Error de conexión con ms_citas: {exc}")
            return []

            
async def cancelar_cita_admin(cita_id: int, token: str = None):
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            #llama a la funcion para cancelar la cita
            ADMIN_TIMEOUT = float(os.getenv("ADMIN_TIMEOUT", 5.0))
            response = await client.patch(f"{CITAS_SERVICE_URL}citas/{cita_id}/cancelar/", headers=headers, timeout=ADMIN_TIMEOUT)
            if response.status_code == 200:
                return response.json()
            return {"error": f"Falló con status {response.status_code}"}
        except httpx.RequestError as exc:
            print(f"Error de conexión con ms_citas: {exc}")
            return {"error": "Servicio de citas no disponible"}

import asyncio

async def get_catalogos():
    #obtiene todos los catalogos de una sola vez
    async with httpx.AsyncClient() as client:
        try:
            sucursales_req = client.get(f"{CITAS_SERVICE_URL}sucursales/", timeout=LIST_TIMEOUT)
            especialidades_req = client.get(f"{CITAS_SERVICE_URL}especialidades/", timeout=LIST_TIMEOUT)
            medicos_req = client.get(f"{CITAS_SERVICE_URL}personal-clinico/", timeout=LIST_TIMEOUT)
            procedimientos_req = client.get(f"{CITAS_SERVICE_URL}procedimientos-tipo/", timeout=LIST_TIMEOUT)
            
            s_res, e_res, m_res, p_res = await asyncio.gather(
                sucursales_req, especialidades_req, medicos_req, procedimientos_req, 
                return_exceptions=True
            )
            
            # Debug: Mostrar en consola si algún catálogo falló por Timeout o red
            if isinstance(s_res, Exception): print(f"Error obteniendo sucursales: {s_res}")
            if isinstance(e_res, Exception): print(f"Error obteniendo especialidades: {e_res}")
            if isinstance(m_res, Exception): print(f"Error obteniendo medicos: {m_res}")
            if isinstance(p_res, Exception): print(f"Error obteniendo procedimientos: {p_res}")
            
            sucursales = extract_results(s_res.json()) if isinstance(s_res, httpx.Response) and s_res.status_code == 200 else []
            especialidades = extract_results(e_res.json()) if isinstance(e_res, httpx.Response) and e_res.status_code == 200 else []
            medicos = extract_results(m_res.json()) if isinstance(m_res, httpx.Response) and m_res.status_code == 200 else []
            procedimientos = extract_results(p_res.json()) if isinstance(p_res, httpx.Response) and p_res.status_code == 200 else []
            
            return {
                "sucursales": sucursales,
                "especialidades": especialidades,
                "medicos": medicos,
                "procedimientos": procedimientos
            }
        except Exception as exc:
            print(f"Error obteniendo catálogos: {exc}")
            return {"sucursales": [], "especialidades": [], "medicos": []}

async def get_disponibilidad(personal_id: int):
    async with httpx.AsyncClient() as client:
        try:
            #consulta si hay horas libres para un medico
            res = await client.get(f"{CITAS_SERVICE_URL}citas/disponibilidad/?personal_id={personal_id}", timeout=DEFAULT_TIMEOUT)
            if res.status_code == 200:
                return res.json()
            return {"error": "No se pudo obtener disponibilidad"}
        except Exception as exc:
            return {"error": str(exc)}

async def reservar_cita(datos_cita: dict, token: str):
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            #guarda una nueva reserva en la base de datos
            res = await client.post(f"{CITAS_SERVICE_URL}citas/", json=datos_cita, headers=headers, timeout=DEFAULT_TIMEOUT)
            if res.status_code == 201:
                return res.json()
            return {"error": res.text, "status_code": res.status_code}
        except Exception as exc:
            return {"error": str(exc)}

async def unirse_lista_espera(datos_espera: dict, token: str):
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            #anota al paciente en la lista de espera
            res = await client.post(f"{CITAS_SERVICE_URL}lista-espera/", json=datos_espera, headers=headers, timeout=DEFAULT_TIMEOUT)
            if res.status_code == 201:
                return res.json()
            return {"error": res.text, "status_code": res.status_code}
        except Exception as exc:
            return {"error": str(exc)}




async def atender_cita(cita_id: int, observaciones: str, receta: list, token: str, completar: bool = True):
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {}
            payload = {
                "observaciones_medicas": observaciones,
                "receta_digital": receta,
                "completar": completar,
            }
            #guarda el detalle medico y finaliza la cita
            res = await client.patch(
                f"{CITAS_SERVICE_URL}citas/{cita_id}/guardar_detalle/",
                json=payload, headers=headers, timeout=DEFAULT_TIMEOUT
            )
            if res.status_code in [200, 204]:
                return res.json()
            return {"error": res.text, "status_code": res.status_code}
        except Exception as exc:
            return {"error": str(exc)}
