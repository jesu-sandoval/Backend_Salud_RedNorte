import asyncio
from ..cliente import auth_client, ficha_client, citas_client

async def obtener_perfil_medico_completo(usuario_id: int, token: str = None):
 
    #busca datos en paralelo
    auth_task = auth_client.get_user_data(usuario_id, token)
    ficha_task = ficha_client.get_ficha_data(usuario_id, token)
    citas_task = citas_client.get_citas_paciente(usuario_id, token)

    #espera resultados
    user_data, ficha_data, citas_data = await asyncio.gather(auth_task, ficha_task, citas_task)

    #revisa si hay error
    if not user_data:
        return {"error": "No se pudo obtener información del usuario"}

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