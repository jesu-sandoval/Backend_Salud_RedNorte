from ninja import NinjaAPI, Schema
from .services.profile_orchestrator import obtener_perfil_medico_completo
from .cliente import citas_client

class PacienteSchema(Schema):
    nombre: str
    rut: str

class PerfilMedicoSchema(Schema):
    id_usuario: int
    paciente: PacienteSchema
    ficha_medica: dict | str = None
    citas: list | dict = None

api = NinjaAPI(title="BFF Red Norte", version="1.0.0")

@api.get("/perfil-completo/{usuario_id}", response=PerfilMedicoSchema)
async def get_perfil_completo(request, usuario_id: int): 
    token = request.headers.get("Authorization")
    data = await obtener_perfil_medico_completo(usuario_id, token)
    return data

@api.get("/agenda-medico/{medico_id}")
async def get_agenda_medico(request, medico_id: int):
    token = request.headers.get("Authorization")
    data = await citas_client.get_agenda_medico(medico_id, token)
    return data

@api.patch("/citas/{cita_id}/cancelar")
async def cancelar_cita(request, cita_id: int):
    token = request.headers.get("Authorization")
    data = await citas_client.cancelar_cita_admin(cita_id, token)
    return data