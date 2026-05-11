import os
import httpx
from ..cliente import citas_client

async def procesar_atencion_clinica(cita_id, datos, token):
    #guarda datos de cita y ficha
    #guarda datos en citas
    cita_res = await citas_client.atender_cita(
        cita_id, datos["observaciones_medicas"], datos["receta_digital"],
        token, completar=datos.get("completar", True)
    )

    if "error" in cita_res:
        return {"error": "No se pudo actualizar la cita", "detalle": cita_res}

    #guarda datos en ficha
    base_url = os.getenv("FICHA_SERVICE_URL") or "http://service-ficha:8002/api/ficha/"
    
    try:
        async with httpx.AsyncClient() as client:
            internal_headers = {} 
            
            #busca o crea ficha
            ficha_id = None
            r_get = await client.get(f"{base_url}ficha/?usuario_id={datos['paciente_id']}", timeout=10.0)
            if r_get.status_code == 200:
                from ..cliente.utils import extract_results
                fichas = extract_results(r_get.json())
                if isinstance(fichas, list) and len(fichas) > 0:
                    ficha_id = fichas[0].get("id")
            
            if not ficha_id:
                r_create = await client.post(f"{base_url}ficha/", json={"usuario_id": datos['paciente_id']}, timeout=10.0)
                if r_create.status_code == 201:
                    ficha_id = r_create.json().get("id")

            if not ficha_id:
                return {"mensaje": "Cita guardada, pero no se pudo sincronizar la ficha clínica", "cita": cita_res}

            #prepara datos clinicos
            alergias_ids = []
            for alg in datos.get("alergias_nuevas", []):
                alg_str = str(alg)
                if not alg_str.isdigit():
                    try:
                        r_alg = await client.post(f"{base_url}alergia/", json={"nombre": alg_str, "tipo": "ALIMENTARIA"}, timeout=5.0)
                        if r_alg.status_code in [200, 201]:
                            alergias_ids.append(r_alg.json().get("id"))
                    except: pass
                else:
                    alergias_ids.append(int(alg_str))

            ficha_payload = {
                "antecedentes_familiares": datos.get("antecedentes_familiares", ""),
                "antecedentes_personales": datos.get("antecedentes_personales", ""),
                "alergias_ids": alergias_ids,
                "enfermedades": datos.get("enfermedades_nuevas", [])
            }

            await client.patch(f"{base_url}ficha/{ficha_id}/", json=ficha_payload, timeout=10.0)

    except Exception as e:
        return {"mensaje": "Cita guardada con errores en sincronización clinica", "error": str(e), "cita": cita_res}

    return {"mensaje": "Atención guardada con éxito", "cita": cita_res}
