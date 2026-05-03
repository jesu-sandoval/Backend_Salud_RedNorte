import asyncio
from ..cliente import auth_client, ficha_client

async def obtener_perfil_medico_completo(usuario_id: int, token: str = None):
 
    #lanzamos ambas tareas simultaneamente 
    auth_task = auth_client.get_user_data(usuario_id, token)
    ficha_task = ficha_client.get_ficha_data(usuario_id, token)

    #esperamos los resultados de ambas
    user_data, ficha_data = await asyncio.gather(auth_task, ficha_task)

    #si alguno falla, manejamos la respuesta elegante 
    if not user_data:
        return {"error": "No se pudo obtener información del usuario"}

    #combinamos y adaptamos los datos para el Frontend
    return {
        "id_usuario": usuario_id,
        "paciente": {
            "nombre": user_data.get("first_name", "N/A"),
            "apellido": user_data.get("last_name", "N/A"),
            "rut": user_data.get("username", "N/A")
        },
        "ficha_medica": ficha_data if ficha_data else "No tiene ficha registrada"
    }