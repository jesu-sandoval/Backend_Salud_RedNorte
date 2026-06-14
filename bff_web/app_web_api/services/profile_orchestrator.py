import asyncio
from ..cliente import auth_client, ficha_client, citas_client

async def obtener_perfil_medico_completo(usuario_id: int, token: str = None):
 
    #busca datos en paralelo
    auth_task = auth_client.get_user_data(usuario_id, token)
    ficha_task = ficha_client.get_ficha_data(usuario_id, token)
    citas_task = citas_client.get_citas_paciente(usuario_id, token)

    #espera resultados
    #espera resultados
    user_data, ficha_data, citas_data = await asyncio.gather(auth_task, ficha_task, citas_task)

    #revisa si hay error
    if not user_data:
        return {"error": "No se pudo obtener información del usuario"}

    # Enriquecer citas del paciente con nombres legibles
    if isinstance(citas_data, list) and len(citas_data) > 0:
        try:
            catalogos_data = await citas_client.get_catalogos()
            medicos = catalogos_data.get("medicos", [])
            sucursales = catalogos_data.get("sucursales", [])
            procedimientos = catalogos_data.get("procedimientos", [])
            
            usuario_ids = [m.get("usuario_id") for m in medicos if m.get("usuario_id")]
            users_map = {}
            if usuario_ids:
                tasks = [auth_client.get_user_data(uid, token) for uid in usuario_ids]
                users_data_list = await asyncio.gather(*tasks, return_exceptions=True)
                users_map = {uid: u_data for uid, u_data in zip(usuario_ids, users_data_list) if isinstance(u_data, dict) and "error" not in u_data}
            
            medicos_map = {}
            for med in medicos:
                u_id = med.get("usuario_id")
                first_name = ""
                last_name = ""
                if u_id and u_id in users_map:
                    u_data = users_map[u_id]
                    first_name = u_data.get('first_name', '')
                    last_name = u_data.get('last_name', '')
                medicos_map[med.get("id")] = f"Dr(a). {first_name} {last_name}".strip()
                
            sucursales_map = {s.get("id"): s.get("nombre") for s in sucursales}
            procedimientos_map = {p.get("id"): p.get("nombre") for p in procedimientos}
            
            for c in citas_data:
                c["medico_nombre"] = medicos_map.get(c.get("personal"), "Médico Asignado")
                c["sucursal_nombre"] = sucursales_map.get(c.get("sucursal"), "Sede Principal")
                c["procedimiento_nombre"] = procedimientos_map.get(c.get("procedimiento_tipo"), "Consulta Médica")
        except Exception as e:
            print(f"Error al enriquecer citas de paciente: {e}")

    #une datos para el front
    return {
        "id_usuario": usuario_id,
        "paciente": {
            "id": user_data.get("id"),
            "username": user_data.get("username"),
            "first_name": user_data.get("first_name") or "",
            "last_name": user_data.get("last_name") or "",
            "nombre": f"{user_data.get('first_name') or ''} {user_data.get('last_name') or ''}".strip() or user_data.get('username', 'Paciente'),
            "rut": user_data.get("rut") or "",
            "dv": user_data.get("dv") or "",
            "email": user_data.get("email") or "",
            "telefono": user_data.get("telefono") or "",
            "fecha_nacimiento": user_data.get("fecha_nacimiento") or "",
            "foto": user_data.get("foto") or "",
            "sexo": user_data.get("sexo") or "",
            "rol_id": user_data.get("rol") or 3,
            "cargo_id": user_data.get("cargo"),
        },
        "ficha_medica": ficha_data,
        "citas": citas_data
    }