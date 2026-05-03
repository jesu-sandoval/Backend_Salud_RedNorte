from ninja import NinjaAPI
from .services.profile_orchestrator import obtener_perfil_medico_completo
from .schemas import PerfilMedicoSchema

api = NinjaAPI(title="BFF Red Norte", version="1.0.0")

@api.get("/perfil-completo/{usuario_id}", response=PerfilMedicoSchema)
async def get_perfil_completo(request, usuario_id: int): 
    token = request.headers.get("Authorization")
    data = await obtener_perfil_medico_completo(usuario_id, token)
    return data