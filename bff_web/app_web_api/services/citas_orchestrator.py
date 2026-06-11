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

    #envio automatico de correo con el resumen si la cita se completa con exito
    if datos.get("completar", True) and "error" not in cita_res:
        try:
            import asyncio
            from . import resend_service
            from ..cliente import auth_client
            
            #obtenemos catalogos
            catalogos_data = await citas_client.get_catalogos()
            
            #buscamos nombres
            sucursales = catalogos_data.get("sucursales", [])
            sucursal_obj = next((s for s in sucursales if s.get("id") == cita_res.get("sucursal")), {})
            sucursal_nombre = sucursal_obj.get("nombre", "Sede Principal")
            
            procedimientos = catalogos_data.get("procedimientos", [])
            proc_obj = next((p for p in procedimientos if p.get("id") == cita_res.get("procedimiento_tipo")), {})
            proc_nombre = proc_obj.get("nombre", "Consulta")
            
            especialidades = catalogos_data.get("especialidades", [])
            esp_obj = next((e for e in especialidades if e.get("id") == proc_obj.get("especialidad")), {})
            especialidad_nombre = esp_obj.get("nombre", "General")
            
            #datos del medico
            medico_nombre = "Medico Tratante"
            firma_digital = datos.get("firma_base64")
            
            medicos = catalogos_data.get("medicos", [])
            med_obj = next((m for m in medicos if m.get("id") == cita_res.get("personal")), {})
            med_user_id = med_obj.get("usuario_id")
            if med_user_id:
                u_data = await auth_client.get_user_data(med_user_id, token)
                if isinstance(u_data, dict) and "error" not in u_data:
                    medico_nombre = f"Dr(a). {u_data.get('first_name', '')} {u_data.get('last_name', '')}".strip()
                    if not firma_digital:
                        #si no se paso firma, la buscamos del perfil del medico
                        firma_digital = u_data.get("firma")
            
            #datos del paciente
            paciente_nombre = datos.get("nombre_contacto") or cita_res.get("nombre_contacto") or "Paciente"
            paciente_rut = datos.get("rut_contacto") or cita_res.get("rut_contacto") or ""
            email_contacto = datos.get("email_contacto") or cita_res.get("email_contacto")
            
            if not email_contacto or not paciente_rut:
                p_data = await auth_client.get_user_data(datos.get("paciente_id"), token)
                if isinstance(p_data, dict) and "error" not in p_data:
                    if not paciente_nombre or paciente_nombre == "Paciente":
                        paciente_nombre = f"{p_data.get('first_name', '')} {p_data.get('last_name', '')}".strip()
                    if not paciente_rut:
                        paciente_rut = p_data.get("rut", "")
                    if not email_contacto:
                        email_contacto = p_data.get("email", "")

            datos_cita_email = {
                "paciente_nombre": paciente_nombre,
                "paciente_rut": paciente_rut,
                "fecha": cita_res.get("fecha_cita"),
                "especialidad_nombre": especialidad_nombre,
                "procedimiento_nombre": proc_nombre,
                "observaciones": cita_res.get("observaciones_medicas") or datos.get("observaciones_medicas", ""),
                "medico_nombre": medico_nombre,
                "email_contacto": email_contacto
            }

            await asyncio.to_thread(
                resend_service.enviar_resumen_atencion,
                datos_cita=datos_cita_email,
                medicamentos=datos.get("receta_digital", []),
                tiene_receta=len(datos.get("receta_digital", [])) > 0,
                firma_base64=firma_digital,
                imagen_receta=datos.get("imagen_receta")
            )
        except Exception as email_err:
            print(f"error enviando resumen de atencion por correo: {str(email_err)}")

    return {"mensaje": "Atención guardada con éxito", "cita": cita_res}
