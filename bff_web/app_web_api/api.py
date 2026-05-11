import os
import asyncio
import time
import httpx
from ninja import NinjaAPI, Schema
from ninja.responses import Response
from .services.profile_orchestrator import obtener_perfil_medico_completo
from .services.citas_orchestrator import procesar_atencion_clinica
from .cliente import citas_client, auth_client, ficha_client
from .cliente.utils import extract_results
class PacienteSchema(Schema):
    nombre: str = ""
    rut: str = ""

class PerfilMedicoSchema(Schema):
    id_usuario: int
    paciente: dict = {}
    ficha_medica: dict = None
    citas: list = []

class RegistroSchema(Schema):
    username: str = ""
    password: str = ""
    first_name: str = ""
    last_name: str = ""
    email: str = ""
    rut: str = ""
    telefono: str = ""
    fecha_nacimiento: str = ""

class CitaReservaSchema(Schema):
    paciente_id: int
    personal: int
    procedimiento_tipo: int
    sucursal: int
    fecha_cita: str
    hora_cita: str
    email_contacto: str = None
    telefono_contacto: str = None
    nombre_contacto: str = None
    rut_contacto: str = None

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

@api.get("/perfil-completo/{usuario_id}")
async def get_perfil_completo(request, usuario_id: int): 
    token = request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None)
    data = await obtener_perfil_medico_completo(usuario_id, token)
    if isinstance(data, dict) and "error" in data:
        return api.create_response(request, data, status=400)
    return data

@api.get("/agenda-medico/{medico_id}")
async def get_agenda_medico(request, medico_id: int):
    token = request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None)
    data = await citas_client.get_agenda_medico(medico_id, token)
    return data

@api.patch("/citas/{cita_id}/cancelar")
async def cancelar_cita(request, cita_id: int):
    token = request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None)
    data = await citas_client.cancelar_cita_admin(cita_id, token)
    return data

@api.get("/citas/detalle/{cita_id}")
async def get_cita_detalle(request, cita_id: int):
    token = request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None)
    url = os.getenv("CITAS_SERVICE_URL") or "http://service-citas:8003/api/citas/"
    async with httpx.AsyncClient() as client:
        try: 
            r = await client.get(f"{url}citas/{cita_id}/", headers={"Authorization": token} if token else {}, timeout=10.0)
            if r.status_code == 200:
                return r.json()
            return api.create_response(request, {"error": "Cita no encontrada"}, status=404)
        except Exception as e:
            return api.create_response(request, {"error": str(e)}, status=500)

@api.get("/catalogos")
async def catalogos(request):
    #lista sucursales y medicos
    data = await citas_client.get_catalogos()
    medicos = data.get("medicos", [])
    #obtiene ids de medicos
    usuario_ids = [med.get("usuario_id") for med in medicos if med.get("usuario_id")]
    
    users_map = {}
    if usuario_ids: 
        token = request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None) 
        tasks = [auth_client.get_user_data(uid, token) for uid in usuario_ids]
        users_data_list = await asyncio.gather(*tasks, return_exceptions=True)
        
        users_map = {uid: u_data for uid, u_data in zip(usuario_ids, users_data_list) if isinstance(u_data, dict) and "error" not in u_data}
        
    #asigna nombres a medicos 
    for med in medicos:
        u_id = med.get("usuario_id")
        #usa datos de auth 
        if u_id and u_id in users_map:
            u_data = users_map[u_id]
            med["first_name"] = u_data.get('first_name', '')
            med["last_name"] = u_data.get('last_name', '')
            nombre_auth = f"{med['first_name']} {med['last_name']}".strip()
            med["nombre_completo"] = nombre_auth if nombre_auth else u_data.get('username')
            med["foto"] = u_data.get("foto") or "https://cdn-icons-png.flaticon.com/512/3774/3774299.png"
        else:
            #usa nombre de citas 
            nombre_bd = med.get("nombre") or med.get("nombre_completo") or med.get("first_name")
            if nombre_bd:
                med["nombre_completo"] = f"Dr(a). {nombre_bd}"
            else:
                med["nombre_completo"] = f"Especialista #{med.get('id', '')}"
            med["foto"] = med.get("foto") or "https://cdn-icons-png.flaticon.com/512/3774/3774299.png"
            #valida nombre para el front
            med["first_name"] = med["nombre_completo"]
            med["last_name"] = ""
    
    return data

class LoginSchema(Schema):
    email: str
    password: str

@api.post("/auth/login")
async def login(request, payload: LoginSchema):
    #login con cookies
    credentials = payload.dict()
    res = await auth_client.login_usuario(credentials)

    if "error" in res:
        return api.create_response(request, {"error": res["error"]}, status=401)
    access_token = res.get("access")
    refresh_token = res.get("refresh")
    
    #envia respuesta
    response = api.create_response(request, {"mensaje": "Login exitoso", "access_token_para_decode": access_token}, status=200)
    
    #guarda cookies  
    response.set_cookie("access_token", access_token, httponly=True, samesite="Lax", max_age=3600)
    response.set_cookie("refresh_token", refresh_token, httponly=True, samesite="Lax", max_age=86400)
    return response

@api.post("/auth/registro")
async def registrar_paciente(request, payload: RegistroSchema):
    #crea usuario en auth
    datos = payload.dict()
    try:
        user_res = await auth_client.crear_usuario(datos)
        
        if not user_res or "error" in user_res:
            raw_error = user_res.get("error", "")
            detalle = "Error desconocido"
            if "already exists" in str(raw_error):
                detalle = "Este usuario o RUT ya se encuentra registrado."
            else:
                detalle = str(raw_error)

            return api.create_response(request, {
                "error": "Validación fallida", 
                "mensaje": detalle,
                "detalle_tecnico": raw_error
            }, status=400)
            
        usuario_id = user_res.get("id")
    except Exception as e:
        print(f"EXCEPCIÓN EN REGISTRO BFF (Paso 1): {str(e)}")
        return api.create_response(request, {"error": "Error de conexión con el servicio de autenticación", "detalle": str(e)}, status=500)
 
    try:
        if usuario_id:
            credenciales = {"email": datos.get("email"), "password": datos.get("password")}
            
            #crea ficha y login
            tasks = [
                ficha_client.crear_ficha(usuario_id),
                auth_client.login_usuario(credenciales)
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            #procesa resultados
            login_res = results[1] if not isinstance(results[1], Exception) else {"error": str(results[1])}
            
            if "error" not in login_res:
                access_token = login_res.get("access")
                refresh_token = login_res.get("refresh")
                
                response = api.create_response(request, {
                    "mensaje": "Registro exitoso", 
                    "user": user_res, 
                    "access_token_para_decode": access_token
                }, status=201)
                
                response.set_cookie("access_token", access_token, httponly=True, samesite="Lax", max_age=3600)
                response.set_cookie("refresh_token", refresh_token, httponly=True, samesite="Lax", max_age=86400)
                return response
    except Exception as e:
        print(f"AVISO: Error en flujo de registro: {str(e)}") 

    return api.create_response(request, {
        "mensaje": "Cuenta creada con éxito. Por favor, inicie sesión.", 
        "user": user_res
    }, status=201)

@api.get("/citas/disponibilidad")
async def consultar_disponibilidad(request, personal_id: int):
    #busca disponibilidad de medico
    return await citas_client.get_disponibilidad(personal_id)


#reserva cita
@api.post("/citas/reservar")
async def reservar_cita(request, payload: CitaReservaSchema):
    token = request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None)
    data = await citas_client.reservar_cita(payload.dict(), token)
    if isinstance(data, dict) and ("error" in data or "detail" in data):
        return api.create_response(request, data, status=400)
    return data

@api.post("/citas/lista-espera")
async def unirse_lista_espera(request, payload: ListaEsperaSchema):
    token = request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None)
    data = await citas_client.unirse_lista_espera(payload.dict(), token)
    if isinstance(data, dict) and ("error" in data or "detail" in data):
        return api.create_response(request, data, status=400)
    return data

@api.get("/dashboard-medico")
async def dashboard_medico(request, medico_id: int):
    token = request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None)
    citas = await citas_client.get_agenda_medico(medico_id, token) 
    citas_enriquecidas = [] 
    paciente_ids = list(set([c.get("paciente_id") for c in citas]))
    pacientes_map = {} 
    for p_id in paciente_ids:
        u_data = await auth_client.get_user_data(p_id, token)
        if u_data:
            pacientes_map[p_id] = {
                "nombre": f"{u_data.get('first_name', '')} {u_data.get('last_name', '')}".strip() or u_data.get('username'),
                "email_auth": u_data.get('email'), "rut_auth": u_data.get('rut') }
    comp_count = 0
    pend_count = 0

    for c in citas: 
        p_info = pacientes_map.get(c.get("paciente_id"), {})
        c["paciente"] = c.get("nombre_contacto") or p_info.get("nombre", f"Paciente #{c.get('paciente_id')}")
        c["rut"] = c.get("rut_contacto") or p_info.get("rut_auth", "---")
        c["email"] = c.get("email_contacto") or p_info.get("email_auth", "---")
        if c.get("estado") == "completada":
            comp_count += 1
        elif c.get("estado") in ["pendiente_confirmacion", "reservada"]:
            pend_count += 1
        citas_enriquecidas.append(c)
            
    return {
        "stats": {
            "atendidos": comp_count,
            "procedimientos_realizados": comp_count,
            "pendientes": pend_count
        },
        "agenda": citas_enriquecidas
    }

class AtenderCitaSchema(Schema):
    paciente_id: int
    observaciones_medicas: str = ""
    receta_digital: list = []
    enfermedades_nuevas: list = []
    alergias_nuevas: list = []
    antecedentes_familiares: str = ""
    antecedentes_personales: str = ""
    completar: bool = True   


@api.patch("/citas/atender/{cita_id}")
async def atender_cita(request, cita_id: int, payload: AtenderCitaSchema):
    token = request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None)
    return await procesar_atencion_clinica(cita_id, payload.dict(), token)


@api.get("/ficha/medicamentos")
async def listar_medicamentos(request):
    #lista medicamentos
    import os
    url = os.getenv("FICHA_SERVICE_URL") or "http://service-ficha:8002/api/ficha/"
    async with __import__('httpx').AsyncClient() as client:
        try:
            r = await client.get(f"{url}medicamento/", timeout=10.0)
            if r.status_code == 200:
                return extract_results(r.json())
            return []
        except Exception:
            return []

@api.get("/ficha/enfermedades")
async def listar_enfermedades(request):
    #lista enfermedades
    import os
    url = os.getenv("FICHA_SERVICE_URL") or "http://service-ficha:8002/api/ficha/"
    async with __import__('httpx').AsyncClient() as client:
        try:
            #usa ruta de enfermedades
            r = await client.get(f"{url}enfermedades/", timeout=10.0)
            if r.status_code == 200:
                return extract_results(r.json())
            return []
        except Exception:
            return []

@api.get("/ficha/alergias")
async def listar_alergias(request):
    #lista alergias
    import os
    url = os.getenv("FICHA_SERVICE_URL") or "http://service-ficha:8002/api/ficha/"
    async with __import__('httpx').AsyncClient() as client:
        try:
            r = await client.get(f"{url}alergia/", timeout=10.0)
            if r.status_code == 200:
                return extract_results(r.json())
            return []
        except Exception:
            return []

@api.get("/auth/usuario/{usuario_id}")
async def get_usuario(request, usuario_id: int):
    #busca usuario por id
    token = request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None)
    data = await auth_client.get_user_data(usuario_id, token)
    if data and "error" not in data:
        return data
    return api.create_response(request, {"error": "Usuario no encontrado o no autorizado"}, status=404)
