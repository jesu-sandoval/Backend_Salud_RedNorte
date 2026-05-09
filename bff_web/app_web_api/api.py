from ninja import NinjaAPI, Schema
from .services.profile_orchestrator import obtener_perfil_medico_completo
from .cliente import citas_client, auth_client, ficha_client
class PacienteSchema(Schema):
    nombre: str
    rut: str

class PerfilMedicoSchema(Schema):
    id_usuario: int
    paciente: PacienteSchema
    ficha_medica: dict | str = None
    citas: list | dict = None

class RegistroSchema(Schema):
    username: str
    password: str
    first_name: str
    last_name: str
    email: str
    rut: str
    telefono: str = ""

class CitaReservaSchema(Schema):
    paciente_id: int
    personal: int
    procedimiento_tipo: int
    sucursal: int
    fecha_cita: str
    hora_cita: str

class ListaEsperaSchema(Schema):
    paciente_id: int
    especialidad: int
    procedimiento_tipo: int
    sucursal: int = None
    medico_preferido: int = None
    dias_preferidos: str = ""
    hora_inicio_pref: str = "08:00:00"
    hora_fin_pref: str = "20:00:00"


api = NinjaAPI(title="BFF Red Norte", version="1.0.0")

@api.get("/perfil-completo/{usuario_id}", response=PerfilMedicoSchema)
async def get_perfil_completo(request, usuario_id: int): 
    token = f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None
    data = await obtener_perfil_medico_completo(usuario_id, token)
    return data

@api.get("/agenda-medico/{medico_id}")
async def get_agenda_medico(request, medico_id: int):
    token = f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None
    data = await citas_client.get_agenda_medico(medico_id, token)
    return data

@api.patch("/citas/{cita_id}/cancelar")
async def cancelar_cita(request, cita_id: int):
    token = f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None
    data = await citas_client.cancelar_cita_admin(cita_id, token)
    return data

@api.get("/catalogos")
async def catalogos(request):
    #devuelve las sucursales especialidades y medicos
    data = await citas_client.get_catalogos()
    return data

class LoginSchema(Schema):
    email: str
    password: str

@api.post("/auth/login")
async def login(request, payload: LoginSchema):
    #endpoint de login que devuelve el Token JWT en una cookie HttpOnly
    credentials = payload.dict()
    res = await auth_client.login_usuario(credentials)

    if "error" in res:
        return api.create_response(request, {"error": res["error"]}, status=401)
    access_token = res.get("access")
    refresh_token = res.get("refresh")
    
    #respuesta
    response = api.create_response(request, {"mensaje": "Login exitoso", "access_token_para_decode": access_token}, status=200)
    
    #establece las cookies  
    response.set_cookie("access_token", access_token, httponly=True, samesite="Lax", max_age=3600)
    response.set_cookie("refresh_token", refresh_token, httponly=True, samesite="Lax", max_age=86400)
    return response

@api.post("/auth/registro")
async def registrar_paciente(request, payload: RegistroSchema):
    #creacion de el usuario en auth 
    datos = payload.dict()
    user_res = await auth_client.crear_usuario(datos)
    if "error" in user_res:
        return api.create_response(request, {"error": "No se pudo registrar el usuario", "detalle": user_res}, status=400)
    usuario_id = user_res.get("id")
    #creacion de la ficha medica
    if usuario_id:
        ficha_res = await ficha_client.crear_ficha(usuario_id)
        if "error" in ficha_res: 
            return {"mensaje": "Usuario creado, pero hubo un error al crear la ficha médica.", "user": user_res}
    return {"mensaje": "Registro exitoso", "user": user_res}

@api.get("/citas/disponibilidad")
async def consultar_disponibilidad(request, personal_id: int):
    #obtiene la disponibilidad de un medico específico
    return await citas_client.get_disponibilidad(personal_id)


#reserva una nueva cita
@api.post("/citas/reservar")
async def reservar_cita(request, payload: CitaReservaSchema):
    token = f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None
    data = await citas_client.reservar_cita(payload.dict(), token)
    return data

@api.post("/citas/lista-espera")
async def unirse_lista_espera(request, payload: ListaEsperaSchema):
    token = f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None
    data = await citas_client.unirse_lista_espera(payload.dict(), token)
    return data

@api.get("/dashboard-medico")
async def dashboard_medico(request, medico_id: int):
    token = f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None
    citas = await citas_client.get_agenda_medico(medico_id, token)
    
    comp_count = 0
    pend_count = 0

    for c in citas:
        if c.get("estado") == "completada":
            comp_count += 1
        elif c.get("estado") in ["pendiente_confirmacion", "reservada"]:
            pend_count += 1
            
    return {
        "stats": {
            "atendidos": comp_count,
            "procedimientos_realizados": comp_count,
            "pendientes": pend_count
        },
        "agenda": citas
    }

class AtenderCitaSchema(Schema):
    paciente_id: int
    observaciones_medicas: str = ""
    receta_digital: list = []
    enfermedades_nuevas: list = []



@api.patch("/citas/atender/{cita_id}")
async def atender_cita(request, cita_id: int, payload: AtenderCitaSchema):
    token = f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None
    datos = payload.dict()
    
    #Actualizar cita
    cita_res = await citas_client.atender_cita(cita_id, datos["observaciones_medicas"], datos["receta_digital"], token)
    if "error" in cita_res:
        return api.create_response(request, {"error": "No se pudo actualizar la cita", "detalle": cita_res}, status=400)
        
    #actualizar Ficha
    if datos["enfermedades_nuevas"]:
        ficha_res = await ficha_client.actualizar_ficha_enfermedades(datos["paciente_id"], datos["enfermedades_nuevas"], token)
        if "error" in ficha_res:
            return {"mensaje": "Cita completada, pero falló la actualización de la ficha médica.", "cita": cita_res}
            
    return {"mensaje": "Atención finalizada con éxito", "cita": cita_res}
