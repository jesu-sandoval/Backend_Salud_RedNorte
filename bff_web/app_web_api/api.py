import os
import asyncio
import httpx
import logging
import uuid
from ninja import NinjaAPI, Schema, File, UploadedFile
from ninja.responses import Response

#importar cliente de cache
from .cliente.redis_client import cache


logger = logging.getLogger(__name__)

from .services.profile_orchestrator import obtener_perfil_medico_completo
from .services.citas_orchestrator import procesar_atencion_clinica
from .services import resend_service
from .cliente import citas_client, auth_client, ficha_client
from .cliente.utils import extract_results, get_token, call_service

def check_and_clear_cache(request, data):
    try:
        if isinstance(data, dict) and "error" in data:
            return

        if request.method in ["POST", "PUT", "PATCH", "DELETE"]:
            path = request.path
            if any(x in path for x in ["sucursales", "especialidades", "personal-clinico", "personal-especialidades", "procedimientos-tipo", "medicamentos", "enfermedades", "alergia", "usuarios", "usuario", "citas"]):
                cache.clear_pattern("catalogos:*")
                cache.delete("citas:sucursales")
                cache.delete("citas:especialidades")
                cache.delete("citas:procedimientos-tipo")
                cache.delete("ficha:medicamentos")
                cache.delete("ficha:enfermedades")
                cache.delete("ficha:alergias")
                cache.delete("citas:personal-clinico")
                cache.delete("citas:personal-especialidades")
                cache.delete("auth:usuarios")
                cache.delete("citas:todas-citas")
    except Exception as e:
        logger.error(f"error al limpiar cache: {e}")

def forward_response(request, data):
    check_and_clear_cache(request, data)
    if isinstance(data, dict) and "error" in data:
        status_code = data.get("status_code", 400)
        try:
            status_code = int(status_code)
            if status_code < 100 or status_code > 599:
                status_code = 400
        except:
            status_code = 400
        return api.create_response(request, data, status=status_code)
    return data



def unwrap_or_error(request, data):
    check_and_clear_cache(request, data)
    if isinstance(data, dict) and "error" in data:
        status_code = data.get("status_code", 400)
        try:
            status_code = int(status_code)
            if status_code < 100 or status_code > 599:
                status_code = 400
        except:
            status_code = 400
        return api.create_response(request, data, status=status_code)
    return extract_results(data)
class PacienteSchema(Schema):
    nombre: str = ""
    rut: str = ""

class EnfermedadSchema(Schema):
    codigo: str
    descripcion: str
    nivel_riesgo: str
    peso_riesgo: int
class AlergiaSchema(Schema):
    nombre: str
    tipo: str = None
    descripcion: str = None

class MedicamentoSchema(Schema):
    codigo: str
    nombre: str
    principio_activo: str = None
    presentacion: str = None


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
    dv: str = ""
    telefono: str = ""
    fecha_nacimiento: str = ""
    sexo: str = ""
class UsuarioCRUDSchema(Schema):
    username: str = ""
    password: str = None
    first_name: str = ""
    last_name: str = ""
    email: str = ""
    rut: str = ""
    dv: str = None
    telefono: str = ""
    fecha_nacimiento: str = None
    sexo: str = ""
    foto: str = None
    firma: str = None
    rol: int = None
    rol_id: int = None
    cargo: int = None
    cargo_id: int = None

class CargoCRUDSchema(Schema):
    id: int = None
    nombre: str = None
class SucursalCRUDSchema(Schema):
    id: int = None
    nombre: str = None
    direccion: str = None
    lng: float = None
    lat: float = None
class EspecialidadCRUDSchema(Schema):
    id: int = None
    nombre: str = None
    descripcion: str = None
    img: str = None

class PersonalClinicoCRUDSchema(Schema):
    id: int = None
    usuario_id: int = None
    sucursal: int = None
    sucursal_id: int = None
    registro_profesional: str = None
    activo: bool = None

class PersonalEspecialidadCRUDSchema(Schema):
    id: int = None
    personal: int = None
    personal_id: int = None
    especialidad: int = None
    especialidad_id: int = None
class ProcedimientoTipoCRUDSchema(Schema):
    id: int = None
    nombre: str = None
    especialidad: int = None
    especialidad_id: int = None
    precio_base: int = None
    nivel_urgencia: int = None

class ContactoSchema(Schema):
    id: int = None
    nombre: str = None
    email: str = None
    telefono: str = None
    asunto: str = None
    mensaje: str = None
    fecha_creacion: str = None
    estado: str = "pendiente"
    respuesta: str = None





class HorarioSchema(Schema):
    medico_id: int
    dia_semana: int
    hora_inicio: str
    hora_fin: str
    sede_id: int


class SolicitarRecuperacionSchema(Schema):
    email: str

class VerificarCodigoSchema(Schema):
    email: str
    codigo: str

class RestablecerContrasenaSchema(Schema):
    email: str
    codigo: str
    password: str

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
    es_lista_espera: bool = False

class ListaEsperaSchema(Schema):
    paciente_id: int
    especialidad: int
    procedimiento_tipo: int
    sucursal: int = None
    medico_preferido: int = None
    dias_preferidos: str = ""
    hora_inicio_pref: str = "08:00:00"
    hora_fin_pref: str = "20:00:00"

async def resolver_detalles_cita_para_correo(payload_dict, token):
    #obtiene catalogos para resolver nombres
    try:
        catalogos_data = await citas_client.get_catalogos()
        
        #sucursal
        sucursales = catalogos_data.get("sucursales", [])
        sucursal_id = payload_dict.get("sucursal")
        sucursal_obj = next((s for s in sucursales if s.get("id") == sucursal_id), {})
        sucursal_nombre = sucursal_obj.get("nombre", "Sede Principal")
        
        #procedimiento y especialidad
        procedimientos = catalogos_data.get("procedimientos", [])
        proc_id = payload_dict.get("procedimiento_tipo")
        proc_obj = next((p for p in procedimientos if p.get("id") == proc_id), {})
        proc_nombre = proc_obj.get("nombre", "Consulta")
        
        especialidades = catalogos_data.get("especialidades", [])
        esp_obj = next((e for e in especialidades if e.get("id") == proc_obj.get("especialidad")), {})
        especialidad_nombre = esp_obj.get("nombre", "General")
        
        #medico
        medicos = catalogos_data.get("medicos", [])
        med_id = payload_dict.get("personal")
        med_obj = next((m for m in medicos if m.get("id") == med_id), {})
        
        medico_nombre = "Medico Tratante"
        u_id = med_obj.get("usuario_id")
        if u_id:
            u_data = await auth_client.get_user_data(u_id, token)
            if isinstance(u_data, dict) and "error" not in u_data:
                medico_nombre = f"Dr(a). {u_data.get('first_name', '')} {u_data.get('last_name', '')}".strip()
        
        return {
            "sucursal_nombre": sucursal_nombre,
            "procedimiento_nombre": proc_nombre,
            "especialidad_nombre": especialidad_nombre,
            "medico_nombre": medico_nombre
        }
    except Exception as e:
        print(f"error resolviendo nombres de cita: {str(e)}")
        return {
            "sucursal_nombre": "Sede Principal",
            "procedimiento_nombre": "Consulta",
            "especialidad_nombre": "General",
            "medico_nombre": "Medico Tratante"
        }



async def obtener_usuario_desde_token(token):
    #obtiene usuario desde token
    if not token or not token.startswith("Bearer "):
        return None
    try:
        import jwt
        token_str = token.split(" ")[1]
        payload = jwt.decode(token_str, options={"verify_signature": False})
        user_id = payload.get("user_id")
        if user_id:
            user_data = await auth_client.get_user_data(user_id, token)
            if isinstance(user_data, dict) and "error" not in user_data:
                return user_data
    except Exception as e:
        print(f"error obteniendo usuario desde token: {str(e)}")
    return None

api = NinjaAPI(
    title="API BFF - Salud RedNorte",
    description="Backend For Frontend. Orquesta y unifica las peticiones web hacia los microservicios de Autenticación, Citas y Fichas.",
    version="1.0.0"
)

@api.get("/perfil-completo/{usuario_id}")
async def get_perfil_completo(request, usuario_id: int): 
    token = get_token(request)
    data = await obtener_perfil_medico_completo(usuario_id, token)
    if isinstance(data, dict) and "error" in data:
        return api.create_response(request, data, status=400)
    return data

@api.get("/agenda-medico/{medico_id}")
async def get_agenda_medico(request, medico_id: int):
    token = get_token(request)
    data = await citas_client.get_agenda_medico(medico_id, token)
    return data

@api.patch("/citas/{cita_id}/cancelar")
async def cancelar_cita(request, cita_id: int):
    token = get_token(request)
    
    #obtenemos los detalles de la cita antes de cancelarla
    url_base = os.getenv("CITAS_SERVICE_URL")
    url_detalle = f"{url_base}citas/{cita_id}/"
    headers = {"Authorization": token} if token else {}
    cita_det = await call_service("GET", url_detalle, headers=headers)
    
    data = await citas_client.cancelar_cita_admin(cita_id, token)
    
    if isinstance(data, dict) and "error" not in data:
        #si se cancelo con exito y tenemos los detalles
        if isinstance(cita_det, dict) and "error" not in cita_det:
            try:
                #obtenemos el rol del usuario que realiza la accion
                usuario = await obtener_usuario_desde_token(token)
                rol_id = usuario.get("rol") if usuario else 3
                cancelado_por_admin = rol_id in [1, 2]
                
                detalles = await resolver_detalles_cita_para_correo(cita_det, token)
                datos_correo = {
                    "paciente_nombre": cita_det.get("nombre_contacto") or "Paciente",
                    "fecha": cita_det.get("fecha_cita"),
                    "hora": cita_det.get("hora_cita")[:5] if cita_det.get("hora_cita") else "",
                    "especialidad_nombre": detalles["especialidad_nombre"],
                    "email_contacto": cita_det.get("email_contacto")
                }
                
                await asyncio.to_thread(
                    resend_service.enviar_cancelacion_cita,
                    datos_correo,
                    cancelado_por_admin
                )
            except Exception as email_err:
                print(f"error al enviar correo de cancelacion: {str(email_err)}")

            try:
                cita_actualizada = await call_service("GET", url_detalle, headers=headers)
                if isinstance(cita_actualizada, dict) and cita_actualizada.get("estado") == "pendiente_confirmacion":
                    detalles_reasig = await resolver_detalles_cita_para_correo(cita_actualizada, token)
                    datos_correo_reasig = {
                        "paciente_nombre": cita_actualizada.get("nombre_contacto") or "Paciente",
                        "fecha": cita_actualizada.get("fecha_cita"),
                        "hora": cita_actualizada.get("hora_cita")[:5] if cita_actualizada.get("hora_cita") else "",
                        "sucursal_nombre": detalles_reasig["sucursal_nombre"],
                        "especialidad_nombre": detalles_reasig["especialidad_nombre"],
                        "medico_nombre": detalles_reasig["medico_nombre"],
                        "email_contacto": cita_actualizada.get("email_contacto")
                    }
                    await asyncio.to_thread(
                        resend_service.enviar_asignacion_lista_espera,
                        datos_correo_reasig
                    )
            except Exception as reasig_err:
                print(f"error al enviar correo de reasignacion en cancelacion: {str(reasig_err)}")
                
    return data

@api.get("/citas/detalle/{cita_id}")
async def get_cita_detalle(request, cita_id: int):
    token = get_token(request)
    url_base = os.getenv("CITAS_SERVICE_URL")
    url = f"{url_base}citas/{cita_id}/"
    headers = {"Authorization": token} if token else {}
    data = await call_service("GET", url, headers=headers)
    
    if "error" in data:
        return api.create_response(request, data, status=data.get("status_code", 404))
    return data

@api.patch("/citas/{cita_id}/confirmar-paciente")
async def confirmar_cita_paciente_bff(request, cita_id: int):
    token = get_token(request)
    data = await citas_client.confirmar_cita_paciente(cita_id, token)
    if isinstance(data, dict) and "error" in data:
        return api.create_response(request, data, status=400)
        
    try:
        detalles = await resolver_detalles_cita_para_correo(data, token)
        datos_correo = {
            "paciente_nombre": data.get("nombre_contacto") or "Paciente",
            "fecha": data.get("fecha_cita"),
            "hora": data.get("hora_cita")[:5] if data.get("hora_cita") else "",
            "sucursal_nombre": detalles["sucursal_nombre"],
            "especialidad_nombre": detalles["especialidad_nombre"],
            "medico_nombre": detalles["medico_nombre"],
            "email_contacto": data.get("email_contacto")
        }
        await asyncio.to_thread(
            resend_service.enviar_confirmacion_reserva,
            datos_correo
        )
    except Exception as email_err:
        print(f"error al enviar correo de confirmacion: {str(email_err)}")
        
    return data

@api.patch("/citas/{cita_id}/rechazar-paciente")
async def rechazar_cita_paciente_bff(request, cita_id: int):
    token = get_token(request)
    data = await citas_client.rechazar_cita_paciente(cita_id, token)
    if isinstance(data, dict) and "error" in data:
        return api.create_response(request, data, status=400)
        
    if isinstance(data, dict) and data.get("estado") == "pendiente_confirmacion":
        try:
            detalles = await resolver_detalles_cita_para_correo(data, token)
            datos_correo = {
                "paciente_nombre": data.get("nombre_contacto") or "Paciente",
                "fecha": data.get("fecha_cita"),
                "hora": data.get("hora_cita")[:5] if data.get("hora_cita") else "",
                "sucursal_nombre": detalles["sucursal_nombre"],
                "especialidad_nombre": detalles["especialidad_nombre"],
                "medico_nombre": detalles["medico_nombre"],
                "email_contacto": data.get("email_contacto")
            }
            await asyncio.to_thread(
                resend_service.enviar_asignacion_lista_espera,
                datos_correo
            )
        except Exception as email_err:
            print(f"error al enviar correo de asignacion por rechazo: {str(email_err)}")
            
    return data


@api.get("/citas")
async def get_todas_las_citas_api(request):
    #intentar leer de cache
    cache_key = "citas:todas-citas"
    cached = cache.get(cache_key)
    if cached:
        return cached
    #obtiene listado global de citas y resuelve nombres de medicos
    token = get_token(request)
    citas_res = await citas_client.get_todas_las_citas(token)
    citas = extract_results(citas_res) if isinstance(citas_res, list) or "error" not in citas_res else []
    
    #obtiene catalogos para medicos y sucursales
    catalogos_data = await citas_client.get_catalogos()
    medicos = catalogos_data.get("medicos", [])
    sucursales = catalogos_data.get("sucursales", [])
    procedimientos = catalogos_data.get("procedimientos", [])
    
    #resuelve nombres de medicos en base a auth
    usuario_ids = [med.get("usuario_id") for med in medicos if med.get("usuario_id")]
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
        medicos_map[med.get("id")] = {
            "nombre_completo": f"Dr(a). {first_name} {last_name}".strip(),
            "especialidad_id": med.get("especialidad_id")
        }
        
    sucursales_map = {s.get("id"): s.get("nombre") for s in sucursales}
    procedimientos_map = {p.get("id"): p.get("nombre") for p in procedimientos}
    
    #enriquece las citas
    citas_enriquecidas = []
    for c in citas:
        medico_info = medicos_map.get(c.get("personal")) or {"nombre_completo": "Medico Desconocido"}
        c["medico_nombre"] = medico_info.get("nombre_completo")
        c["sucursal_nombre"] = sucursales_map.get(c.get("sucursal"), "Sede Desconocida")
        c["procedimiento_nombre"] = procedimientos_map.get(c.get("procedimiento_tipo"), "Procedimiento Desconocido")
        citas_enriquecidas.append(c)
        
    #guardar en cache por 5 minutos
    cache.set(cache_key, citas_enriquecidas, expire_seconds=300)
    return citas_enriquecidas

def format_rut_chileno(rut_val, dv_val=None):
    if not rut_val:
        return ""
    clean_rut = "".join(c for c in str(rut_val) if c.isalnum())
    
    if not dv_val and "-" in str(rut_val):
        parts = str(rut_val).split("-")
        clean_rut = "".join(c for c in parts[0] if c.isalnum())
        dv_val = "".join(c for c in parts[1] if c.isalnum())
    elif not dv_val and len(clean_rut) > 1:
        suma = 0
        factor = 2
        for c in reversed(clean_rut):
            if c.isdigit():
                suma += int(c) * factor
                factor = 2 if factor == 7 else factor + 1
        dv_esperado = 11 - (suma % 11)
        if dv_esperado == 11:
            dv_val = '0'
        elif dv_esperado == 10:
            dv_val = 'K'
        else:
            dv_val = str(dv_esperado)
            
    formatted_rut = ""
    for idx, char in enumerate(reversed(clean_rut)):
        formatted_rut = char + ("." if idx > 0 and idx % 3 == 0 else "") + formatted_rut
        
    if dv_val:
        return f"{formatted_rut}-{str(dv_val).upper()}"
    return formatted_rut

@api.get("/catalogos")
async def catalogos(request, limit: int = None, offset: int = 0): 
    #intentar leer de cache
    cache_key = f"catalogos:limit:{limit}:offset:{offset}"
    cached_data = cache.get(cache_key)
    if cached_data:
        return cached_data

    #obtener catalogos generales
    data = await citas_client.get_catalogos()
    #verificar error
    if not isinstance(data, dict) or "error" in data:
        return forward_response(request, data)

    medicos = data.get("medicos", [])
    especialidades = data.get("especialidades", [])
    sucursales = data.get("sucursales", [])

    #filtrar medicos duplicados por usuario_id
    medicos_unicos = []
    usuario_ids_vistos = set()
    for med in medicos:
        u_id = med.get("usuario_id")
        if u_id:
            if u_id in usuario_ids_vistos:
                continue
            usuario_ids_vistos.add(u_id)
        medicos_unicos.append(med)

    #paginar medicos si se especifica limit
    total_medicos = len(medicos_unicos)
    if limit is not None:
        medicos_pagina = medicos_unicos[offset:offset+limit]
    else:
        medicos_pagina = medicos_unicos

    usuario_ids = [med.get("usuario_id") for med in medicos_pagina if med.get("usuario_id")]
    
    users_map = {}
    if usuario_ids: 
        token = get_token(request) 
        tasks = [auth_client.get_user_data(uid, token) for uid in usuario_ids]
        users_data_list = await asyncio.gather(*tasks, return_exceptions=True)
        
        users_map = {uid: u_data for uid, u_data in zip(usuario_ids, users_data_list) if isinstance(u_data, dict) and "error" not in u_data}
        
    #asigna nombres y fotos a medicos de la pagina actual
    medicos_recortados = []
    for med in medicos_pagina:
        u_id = med.get("usuario_id")
        foto = "https://cdn-icons-png.flaticon.com/512/3774/3774299.png"
        firma = ""
        nombre_completo = ""

        if u_id and u_id in users_map:
            u_data = users_map[u_id]
            first_name = u_data.get('first_name', '')
            last_name = u_data.get('last_name', '')
            rut = u_data.get('rut', '')
            dv = u_data.get('dv', '')
            
            if rut and not dv:
                formatted_temp = format_rut_chileno(rut, None)
                if "-" in formatted_temp:
                    dv = formatted_temp.split("-")[1]
            
            nombre_auth = f"{first_name} {last_name}".strip()
            rut_formateado = format_rut_chileno(rut, dv)
            if rut_formateado:
                nombre_completo = f"Dr. {nombre_auth} ({rut_formateado})"
            else:
                nombre_completo = f"Dr. {nombre_auth}" if nombre_auth else u_data.get('username')
                
            foto = u_data.get("foto") or foto
            firma = u_data.get("firma", "")
        else:
            nombre_bd = med.get("nombre") or med.get("nombre_completo") or med.get("first_name")
            if nombre_bd:
                nombre_completo = f"Dr(a). {nombre_bd}"
            else:
                nombre_completo = f"Especialista #{med.get('id', '')}"
            foto = med.get("foto") or foto

        #recortar campos del medico
        medicos_recortados.append({
            "id": med.get("id"),
            "usuario_id": u_id,
            "nombre_completo": nombre_completo,
            "foto": foto,
            "registro_profesional": med.get("registro_profesional") or med.get("registro"),
            "especialidades": [
                {"id": esp.get("id"), "nombre": esp.get("nombre")}
                for esp in med.get("especialidades", [])
            ] if isinstance(med.get("especialidades"), list) else [],
            "sucursal": med.get("sucursal"),
            "firma": signature if (signature := med.get("firma") or firma) else ""
        })

    #recortar especialidades
    especialidades_recortadas = [
        {
            "id": esp.get("id"),
            "nombre": esp.get("nombre"),
            "descripcion": esp.get("descripcion")
        } for esp in especialidades
    ]

    #recortar sucursales
    sucursales_recortadas = [
        {
            "id": suc.get("id"),
            "nombre": suc.get("nombre"),
            "direccion": suc.get("direccion"),
            "lat": suc.get("lat"),
            "lng": suc.get("lng")
        } for suc in sucursales
    ]

    #recortar procedimientos
    procedimientos = data.get("procedimientos", [])
    procedimientos_recortados = [
        {
            "id": p.get("id"),
            "nombre": p.get("nombre"),
            "especialidad": p.get("especialidad"),
            "precio_base": p.get("precio_base"),
            "nivel_urgencia": p.get("nivel_urgencia")
        } for p in procedimientos
    ]

    response_data = {
        "medicos": medicos_recortados,
        "especialidades": especialidades_recortadas,
        "sucursales": sucursales_recortadas,
        "procedimientos": procedimientos_recortados,
        "total_medicos": total_medicos,
        "limit": limit,
        "offset": offset
    }

    #guardar en cache por 5 minutos si no esta vacio
    if len(especialidades_recortadas) > 0 or len(sucursales_recortadas) > 0:
        cache.set(cache_key, response_data, expire_seconds=300)
    return response_data

@api.post("/auth/solicitar-recuperacion")
async def solicitar_recuperacion_api(request, payload: SolicitarRecuperacionSchema):
    #solicita codigo y envia correo de recuperacion
    res = await auth_client.solicitar_recuperacion(payload.email)
    if isinstance(res, dict) and "error" in res:
        return api.create_response(request, res, status=res.get("status_code", 400))
        
    codigo = res.get("codigo")
    #enviar correo con el codigo mediante resend
    try:
        #orquestar envio de correo usando resend
        resend_service.enviar_correo(
            destinatario=payload.email,
            asunto="Codigo de Recuperacion - Salud Red Norte",
            html=f"<p>Hola,</p><p>Has solicitado restablecer tu contrasena. Tu codigo de verificacion es:</p><h3>{codigo}</h3><p>Este codigo expira en 15 minutos.</p>"
        )
    except Exception as e:
        print(f"AVISO: No se pudo enviar el correo de recuperacion: {str(e)}")
        
    return {"mensaje": "Codigo de recuperacion enviado con exito"}

@api.post("/auth/verificar-codigo")
async def verificar_codigo_api(request, payload: VerificarCodigoSchema):
    #verifica codigo ingresado por el usuario
    res = await auth_client.verificar_codigo(payload.email, payload.codigo)
    if isinstance(res, dict) and "error" in res:
        return api.create_response(request, res, status=res.get("status_code", 400))
    return res

@api.post("/auth/restablecer-contrasena")
async def restablecer_contrasena_api(request, payload: RestablecerContrasenaSchema):
    #restablece la contrasena del usuario
    res = await auth_client.restablecer_contrasena(payload.email, payload.codigo, payload.password)
    if isinstance(res, dict) and "error" in res:
        return api.create_response(request, res, status=res.get("status_code", 400))
    return res


class LoginSchema(Schema):
    email: str
    password: str

@api.post("/auth/login")
async def login(request, payload: LoginSchema): #inicio login
    credentials = payload.dict()
    res = await auth_client.login_usuario(credentials)

    if "error" in res: #si hay error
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


@api.post("/citas/reservar")
async def reservar_cita(request, payload: CitaReservaSchema): #inicio reservar
    token = get_token(request)
    data = await citas_client.reservar_cita(payload.dict(), token)

    if isinstance(data, dict) and ("error" in data or "detail" in data):
        return api.create_response(request, data, status=400)

    #envio automatico de correo de confirmacion
    try:
        detalles = await resolver_detalles_cita_para_correo(payload.dict(), token)
        datos_correo = {
            "paciente_nombre": payload.nombre_contacto or "Paciente",
            "fecha": payload.fecha_cita,
            "hora": payload.hora_cita[:5] if payload.hora_cita else "",
            "sucursal_nombre": detalles["sucursal_nombre"],
            "especialidad_nombre": detalles["especialidad_nombre"],
            "medico_nombre": detalles["medico_nombre"],
            "email_contacto": payload.email_contacto
        }
        
        if payload.es_lista_espera:
            await asyncio.to_thread(
                resend_service.enviar_asignacion_lista_espera,
                datos_correo
            )
        else:
            await asyncio.to_thread(
                resend_service.enviar_confirmacion_reserva,
                datos_correo
            )
    except Exception as email_err:
        print(f"error al enviar correo de reserva: {str(email_err)}")

    return data

@api.post("/citas/lista-espera")
async def unirse_lista_espera(request, payload: ListaEsperaSchema):
    token = get_token(request)
    payload_dict = payload.dict()
    
    data = await citas_client.unirse_lista_espera(payload_dict, token)
    if isinstance(data, dict) and ("error" in data or "detail" in data):
        return api.create_response(request, data, status=400)
    return data

class BloqueAtencionBffSchema(Schema):
    medico_id: int
    fecha: str
    hora_inicio: str
    hora_fin: str

@api.post("/citas/bloques-atencion")
async def crear_bloque_atencion_bff(request, payload: BloqueAtencionBffSchema):
    token = get_token(request)
    url_base = os.getenv("CITAS_SERVICE_URL")
    headers = {"Authorization": token} if token else {}
    
    # 1. Obtener personal_id y sucursal desde medico_id
    personal_res = await call_service("GET", f"{url_base}personal-clinico/?usuario_id={payload.medico_id}", headers=headers)
    personal_list = extract_results(personal_res)
    if not isinstance(personal_list, list) or len(personal_list) == 0:
        return api.create_response(request, {"error": "Médico no encontrado en personal clínico"}, status=404)
    
    personal_data = personal_list[0]
    personal_id = personal_data.get("id")
    sucursal_id = personal_data.get("sucursal")
    
    # 2. Obtener especialidad del personal
    espec_res = await call_service("GET", f"{url_base}personal-especialidades/?personal={personal_id}", headers=headers)
    espec_list = extract_results(espec_res)
    if not isinstance(espec_list, list) or len(espec_list) == 0:
        return api.create_response(request, {"error": "El médico no tiene una especialidad asignada"}, status=400)
    
    especialidad_id = espec_list[0].get("especialidad")
    
    # 3. Construir payload final para service_citas
    datos_bloque = {
        "personal": personal_id,
        "sucursal": sucursal_id,
        "especialidad": especialidad_id,
        "fecha": payload.fecha,
        "hora_inicio": payload.hora_inicio,
        "hora_fin": payload.hora_fin
    }
    
    data = await citas_client.crear_bloque_atencion(datos_bloque, token)
    if isinstance(data, dict) and "error" in data:
        return api.create_response(request, data, status=400)

    # Verificar si hubo una cita asignada automáticamente desde la lista de espera
    if isinstance(data, dict) and "cita_asignada" in data:
        cita_asignada = data["cita_asignada"]
        try:
            detalles = await resolver_detalles_cita_para_correo(cita_asignada, token)
            datos_correo = {
                "paciente_nombre": cita_asignada.get("nombre_contacto") or "Paciente",
                "fecha": cita_asignada.get("fecha_cita"),
                "hora": cita_asignada.get("hora_cita")[:5] if cita_asignada.get("hora_cita") else "",
                "sucursal_nombre": detalles["sucursal_nombre"],
                "especialidad_nombre": detalles["especialidad_nombre"],
                "medico_nombre": detalles["medico_nombre"],
                "email_contacto": cita_asignada.get("email_contacto")
            }
            await asyncio.to_thread(
                resend_service.enviar_asignacion_lista_espera,
                datos_correo
            )
        except Exception as email_err:
            print(f"error al enviar correo de asignacion lista espera: {str(email_err)}")
            
    return data

@api.get("/dashboard-medico")
async def dashboard_medico(request, medico_id: int):
    token = get_token(request)
    citas = await citas_client.get_agenda_medico(medico_id, token) 
    
    #busca pacientes en paralelo
    paciente_ids = list(set([c.get("paciente_id") for c in citas if c.get("paciente_id")]))
    tasks = [auth_client.get_user_data(p_id, token) for p_id in paciente_ids]
    users_data = await asyncio.gather(*tasks, return_exceptions=True)
    
    pacientes_map = {uid: u_data for uid, u_data in zip(paciente_ids, users_data) if isinstance(u_data, dict)}
    
    comp_count = 0
    pend_count = 0

    citas_enriquecidas = []
    for c in citas: 
        u_data = pacientes_map.get(c.get("paciente_id"), {})
        
        #extrae info del usuario
        nombre_auth = f"{u_data.get('first_name', '')} {u_data.get('last_name', '')}".strip() or u_data.get('username')
        
        c["paciente"] = c.get("nombre_contacto") or nombre_auth or f"Paciente #{c.get('paciente_id')}"
        c["rut"] = c.get("rut_contacto") or u_data.get("rut", "---")
        c["email"] = c.get("email_contacto") or u_data.get("email", "---")
        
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
    firma_base64: str = None
    imagen_receta: str = None


@api.patch("/citas/atender/{cita_id}")
async def atender_cita(request, cita_id: int, payload: AtenderCitaSchema):
    token = get_token(request)
    return await procesar_atencion_clinica(cita_id, payload.dict(), token)


class FichaMedicaSchema(Schema):
    usuario_id: int
    grupo_sanguineo: str
    peso: float = None
    altura: float = None
    antecedentes_familiares: str = ""
    antecedentes_personales: str = ""
    alergias: list[int] = []
    alergias_ids: list[int] = []
    enfermedades: list[str] = []

@api.post("/ficha/ficha")
async def create_ficha_medica_endpoint(request, payload: FichaMedicaSchema):
    #crear ficha medica
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    url = f"{os.getenv('FICHA_SERVICE_URL')}ficha/"
    datos = payload.dict(exclude_unset=True)
    res = await call_service("POST", url, json=datos, headers=headers)
    return forward_response(request, res)

@api.put("/ficha/{int:ficha_id}")
async def update_ficha_medica_endpoint(request, ficha_id: int, payload: FichaMedicaSchema):
    #actualizar ficha medica
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    url = f"{os.getenv('FICHA_SERVICE_URL')}ficha/{ficha_id}/"
    datos = payload.dict(exclude_unset=True)
    res = await call_service("PUT", url, json=datos, headers=headers)
    return forward_response(request, res)


@api.get("/ficha/medicamentos")
async def listar_medicamentos(request):
    #intentar leer de cache
    cache_key = "ficha:medicamentos"
    cached = cache.get(cache_key)
    if cached:
        return cached
    #lista medicamentos
    url_base = os.getenv("FICHA_SERVICE_URL")
    url = f"{url_base}medicamentos/"
    data = await call_service("GET", url)
    res_final = unwrap_or_error(request, data) if "error" not in data else []
    if isinstance(res_final, list) or (isinstance(res_final, dict) and "error" not in res_final):
        #guardar en cache por 5 minutos
        cache.set(cache_key, res_final, expire_seconds=300)
    return res_final

@api.get("/ficha/enfermedades")
async def listar_enfermedades(request):
    #intentar leer de cache
    cache_key = "ficha:enfermedades"
    cached = cache.get(cache_key)
    if cached:
        return cached
    #lista enfermedades
    url_base = os.getenv("FICHA_SERVICE_URL")
    url = f"{url_base}enfermedades/"
    data = await call_service("GET", url)
    res_final = unwrap_or_error(request, data) if "error" not in data else []
    if isinstance(res_final, list) or (isinstance(res_final, dict) and "error" not in res_final):
        #guardar en cache por 5 minutos
        cache.set(cache_key, res_final, expire_seconds=300)
    return res_final

@api.get("/ficha/alergias")
async def listar_alergias(request):
    #intentar leer de cache
    cache_key = "ficha:alergias"
    cached = cache.get(cache_key)
    if cached:
        return cached
    #lista alergias
    url_base = os.getenv("FICHA_SERVICE_URL")
    url = f"{url_base}alergia/"
    data = await call_service("GET", url)
    res_final = unwrap_or_error(request, data) if "error" not in data else []
    if isinstance(res_final, list) or (isinstance(res_final, dict) and "error" not in res_final):
        #guardar en cache por 5 minutos
        cache.set(cache_key, res_final, expire_seconds=300)
    return res_final

@api.post("/ficha/enfermedades")
async def crear_enfermedad(request, payload: EnfermedadSchema):
    url_base = os.getenv("FICHA_SERVICE_URL")
    return forward_response(request, await call_service("POST", f"{url_base}enfermedades/", json=payload.dict()))

@api.put("/ficha/enfermedades/{id}")
async def actualizar_enfermedad(request, id: int, payload: EnfermedadSchema):
    url_base = os.getenv("FICHA_SERVICE_URL")
    return forward_response(request, await call_service("PUT", f"{url_base}enfermedades/{id}/", json=payload.dict()))

@api.delete("/ficha/enfermedades/{id}")
async def eliminar_enfermedad(request, id: int):
    url_base = os.getenv("FICHA_SERVICE_URL")
    return forward_response(request, await call_service("DELETE", f"{url_base}enfermedades/{id}/"))

@api.post("/ficha/alergias")
async def crear_alergia(request, payload: AlergiaSchema):
    url_base = os.getenv("FICHA_SERVICE_URL")
    return forward_response(request, await call_service("POST", f"{url_base}alergia/", json=payload.dict()))

@api.put("/ficha/alergias/{id}")
async def actualizar_alergia(request, id: int, payload: AlergiaSchema):
    url_base = os.getenv("FICHA_SERVICE_URL")
    return forward_response(request, await call_service("PUT", f"{url_base}alergia/{id}/", json=payload.dict()))

@api.delete("/ficha/alergias/{id}")
async def eliminar_alergia(request, id: int):
    url_base = os.getenv("FICHA_SERVICE_URL")
    return forward_response(request, await call_service("DELETE", f"{url_base}alergia/{id}/"))

@api.post("/ficha/medicamentos")
async def crear_medicamento(request, payload: MedicamentoSchema):
    url_base = os.getenv("FICHA_SERVICE_URL")
    return forward_response(request, await call_service("POST", f"{url_base}medicamentos/", json=payload.dict()))

@api.put("/ficha/medicamentos/{id}")
async def actualizar_medicamento(request, id: int, payload: MedicamentoSchema):
    url_base = os.getenv("FICHA_SERVICE_URL")
    return forward_response(request, await call_service("PUT", f"{url_base}medicamentos/{id}/", json=payload.dict()))

@api.delete("/ficha/medicamentos/{id}")
async def eliminar_medicamento(request, id: int):
    url_base = os.getenv("FICHA_SERVICE_URL")
    return forward_response(request, await call_service("DELETE", f"{url_base}medicamentos/{id}/"))


def transformar_usuario_response(user, request=None):
    if isinstance(user, dict):
        if "rol" in user:
            user["rol_id"] = user.get("rol")
        if "cargo" in user:
            user["cargo_id"] = user.get("cargo")

        firma = user.get("firma")
        if firma and "firmas-privadas" in firma and "/storage/v1/object/" in firma:
            #corregir firma antigua
            filename = firma.split("/")[-1]
            if request:
                base_uri = request.build_absolute_uri('/')
                user["firma"] = f"{base_uri.rstrip('/')}/api/v1/storage/render/firmas-privadas/{filename}"
            else:
                user["firma"] = f"/api/v1/storage/render/firmas-privadas/{filename}"
    return user

@api.get("/auth/usuario")
async def list_usuarios(request):
    #intentar leer de cache
    cache_key = "auth:usuarios"
    cached = cache.get(cache_key)
    if cached:
        return cached
    #usuarios
    token = get_token(request)
    data = await auth_client.get_usuarios(token)
    if isinstance(data, dict) and "error" in data:
        return api.create_response(request, data, status=data.get("status_code", 400))
    res_final = unwrap_or_error(request, data)
    if isinstance(res_final, list):
        res_final = [transformar_usuario_response(u, request) for u in res_final]
        #guardar en cache por 5 minutos
        cache.set(cache_key, res_final, expire_seconds=300)
    return res_final

@api.post("/auth/usuario")
async def create_usuario_crud(request, payload: UsuarioCRUDSchema):
#crear
    token = get_token(request)
    datos = payload.dict(exclude_unset=True)
#rol
    if "rol_id" in datos and datos["rol_id"] is not None:
        datos["rol"] = datos.pop("rol_id")
#cargo
    if "cargo_id" in datos and datos["cargo_id"] is not None:
        datos["cargo"] = datos.pop("cargo_id")
    
    res = await auth_client.crear_usuario_admin(datos, token)
    if isinstance(res, dict) and "error" in res:
        return api.create_response(request, res, status=res.get("status_code", 400))
    return transformar_usuario_response(res, request)

@api.get("/auth/usuario/{usuario_id}")
async def get_usuario(request, usuario_id: int):
#buscar
    token = get_token(request)
    data = await auth_client.get_user_data(usuario_id, token)
    if data and "error" not in data:
        return transformar_usuario_response(data, request)
    return api.create_response(request, {"error": "Usuario no encontrado o no autorizado"}, status=404)

@api.put("/auth/usuario/{usuario_id}")
async def update_usuario_crud(request, usuario_id: int, payload: UsuarioCRUDSchema):
#actualizar
    token = get_token(request)
    datos = payload.dict(exclude_unset=True)
#rol
    if "rol_id" in datos and datos["rol_id"] is not None:
        datos["rol"] = datos.pop("rol_id")
#cargo
    if "cargo_id" in datos and datos["cargo_id"] is not None:
        datos["cargo"] = datos.pop("cargo_id")
        
    res = await auth_client.actualizar_usuario(usuario_id, datos, token, partial=False)
    if isinstance(res, dict) and "error" in res:
        return api.create_response(request, res, status=res.get("status_code", 400))
    check_and_clear_cache(request, res)
    return transformar_usuario_response(res, request)

@api.patch("/auth/usuario/{usuario_id}")
async def patch_usuario_crud(request, usuario_id: int, payload: UsuarioCRUDSchema):
#parcial
    token = get_token(request)
    datos = payload.dict(exclude_unset=True)
#rol
    if "rol_id" in datos and datos["rol_id"] is not None:
        datos["rol"] = datos.pop("rol_id")
#cargo
    if "cargo_id" in datos and datos["cargo_id"] is not None:
        datos["cargo"] = datos.pop("cargo_id")
        
    res = await auth_client.actualizar_usuario(usuario_id, datos, token, partial=True)
    if isinstance(res, dict) and "error" in res:
        return api.create_response(request, res, status=res.get("status_code", 400))
    check_and_clear_cache(request, res)
    return transformar_usuario_response(res, request)

@api.delete("/auth/usuario/{usuario_id}")
async def delete_usuario_crud(request, usuario_id: int):
    #eliminar usuario
    token = get_token(request)
    res = await auth_client.eliminar_usuario(usuario_id, token)
    if isinstance(res, dict) and "error" in res:
        return api.create_response(request, res, status=res.get("status_code", 400))
    check_and_clear_cache(request, res)
    return res


#cargos
@api.get("/cargos")
async def list_cargos(request):
    url_base = os.getenv("AUTH_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    res = await call_service("GET", f"{url_base}cargo/", headers=headers)
    return unwrap_or_error(request, res)

@api.post("/cargos")
async def create_cargo(request, payload: CargoCRUDSchema):
    url_base = os.getenv("AUTH_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    return forward_response(request, await call_service("POST", f"{url_base}cargo/", json=datos, headers=headers))

@api.get("/cargos/{cargo_id}")
async def get_cargo(request, cargo_id: int):
    url_base = os.getenv("AUTH_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    return forward_response(request, await call_service("GET", f"{url_base}cargo/{cargo_id}/", headers=headers))

@api.put("/cargos/{cargo_id}")
async def update_cargo(request, cargo_id: int, payload: CargoCRUDSchema):
    url_base = os.getenv("AUTH_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    return forward_response(request, await call_service("PUT", f"{url_base}cargo/{cargo_id}/", json=datos, headers=headers))

@api.patch("/cargos/{cargo_id}")
async def patch_cargo(request, cargo_id: int, payload: CargoCRUDSchema):
    url_base = os.getenv("AUTH_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    return forward_response(request, await call_service("PATCH", f"{url_base}cargo/{cargo_id}/", json=datos, headers=headers))

@api.delete("/cargos/{cargo_id}")
async def delete_cargo(request, cargo_id: int):
    url_base = os.getenv("AUTH_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    return forward_response(request, await call_service("DELETE", f"{url_base}cargo/{cargo_id}/", headers=headers))


# --- CRUD de Sucursales ---

@api.get("/citas/sucursales")
async def list_sucursales(request):
    #intentar leer de cache
    cache_key = "citas:sucursales"
    cached = cache.get(cache_key)
    if cached:
        return cached
    #lista todas las sucursales
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    res = await call_service("GET", f"{url_base}sucursales/", headers=headers)
    res_final = unwrap_or_error(request, res)
    if isinstance(res_final, list) or (isinstance(res_final, dict) and "error" not in res_final):
        #guardar en cache por 5 minutos
        cache.set(cache_key, res_final, expire_seconds=300)
    return res_final

@api.post("/citas/sucursales")
async def create_sucursal(request, payload: SucursalCRUDSchema):
    #crea una nueva sucursal
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    return forward_response(request, await call_service("POST", f"{url_base}sucursales/", json=datos, headers=headers))

@api.get("/citas/sucursales/{id}")
async def get_sucursal(request, id: int):
    #obtiene una sucursal por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    return forward_response(request, await call_service("GET", f"{url_base}sucursales/{id}/", headers=headers))

@api.put("/citas/sucursales/{id}")
async def update_sucursal(request, id: int, payload: SucursalCRUDSchema):
    #actualiza una sucursal por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    return forward_response(request, await call_service("PUT", f"{url_base}sucursales/{id}/", json=datos, headers=headers))

@api.patch("/citas/sucursales/{id}")
async def patch_sucursal(request, id: int, payload: SucursalCRUDSchema):
    #actualiza parcialmente una sucursal
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    return forward_response(request, await call_service("PATCH", f"{url_base}sucursales/{id}/", json=datos, headers=headers))

@api.delete("/citas/sucursales/{id}")
async def delete_sucursal(request, id: int):
    #elimina una sucursal por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    return forward_response(request, await call_service("DELETE", f"{url_base}sucursales/{id}/", headers=headers))


# --- CRUD de Especialidades ---

@api.get("/citas/especialidades")
async def list_especialidades(request):
    #intentar leer de cache
    cache_key = "citas:especialidades"
    cached = cache.get(cache_key)
    if cached:
        return cached
    #lista todas las especialidades
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    res = await call_service("GET", f"{url_base}especialidades/", headers=headers)
    res_final = unwrap_or_error(request, res)
    if isinstance(res_final, list) or (isinstance(res_final, dict) and "error" not in res_final):
        #guardar en cache por 5 minutos
        cache.set(cache_key, res_final, expire_seconds=300)
    return res_final

@api.post("/citas/especialidades")
async def create_especialidad(request, payload: EspecialidadCRUDSchema):
    #crea una nueva especialidad
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    return forward_response(request, await call_service("POST", f"{url_base}especialidades/", json=datos, headers=headers))

@api.get("/citas/especialidades/{id}")
async def get_especialidad(request, id: int):
    #obtiene una especialidad por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    return forward_response(request, await call_service("GET", f"{url_base}especialidades/{id}/", headers=headers))

@api.put("/citas/especialidades/{id}")
async def update_especialidad(request, id: int, payload: EspecialidadCRUDSchema):
    #actualiza una especialidad por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    return forward_response(request, await call_service("PUT", f"{url_base}especialidades/{id}/", json=datos, headers=headers))

@api.patch("/citas/especialidades/{id}")
async def patch_especialidad(request, id: int, payload: EspecialidadCRUDSchema):
    #actualiza parcialmente una especialidad
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    return forward_response(request, await call_service("PATCH", f"{url_base}especialidades/{id}/", json=datos, headers=headers))

@api.delete("/citas/especialidades/{id}")
async def delete_especialidad(request, id: int):
    #elimina una especialidad por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    return forward_response(request, await call_service("DELETE", f"{url_base}especialidades/{id}/", headers=headers))


# --- CRUD de Personal Clinico ---

@api.get("/citas/personal-clinico")
async def list_personal_clinico(request):
    #intentar leer de cache
    cache_key = "citas:personal-clinico"
    cached = cache.get(cache_key)
    if cached:
        return cached
    #lista todo el personal clinico
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    res = await call_service("GET", f"{url_base}personal-clinico/", headers=headers)
    res_final = unwrap_or_error(request, res)
    if isinstance(res_final, list) or (isinstance(res_final, dict) and "error" not in res_final):
        #guardar en cache por 5 minutos
        cache.set(cache_key, res_final, expire_seconds=300)
    return res_final

@api.post("/citas/personal-clinico")
async def create_personal_clinico(request, payload: PersonalClinicoCRUDSchema):
    #crea nuevo personal clinico
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    #mapear relacion sucursal
    if "sucursal_id" in datos and datos["sucursal_id"] is not None:
        datos["sucursal"] = datos.pop("sucursal_id")
    return forward_response(request, await call_service("POST", f"{url_base}personal-clinico/", json=datos, headers=headers))

@api.get("/citas/personal-clinico/{id}")
async def get_personal_clinico(request, id: int):
    #obtiene personal clinico por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    res = await call_service("GET", f"{url_base}personal-clinico/{id}/", headers=headers)
    return unwrap_or_error(request, res)

@api.put("/citas/personal-clinico/{id}")
async def update_personal_clinico(request, id: int, payload: PersonalClinicoCRUDSchema):
    #actualiza personal clinico por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    #mapear relacion sucursal
    if "sucursal_id" in datos and datos["sucursal_id"] is not None:
        datos["sucursal"] = datos.pop("sucursal_id")
    return forward_response(request, await call_service("PUT", f"{url_base}personal-clinico/{id}/", json=datos, headers=headers))

@api.patch("/citas/personal-clinico/{id}")
async def patch_personal_clinico(request, id: int, payload: PersonalClinicoCRUDSchema):
    #actualiza parcialmente personal clinico
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    #mapear relacion sucursal
    if "sucursal_id" in datos and datos["sucursal_id"] is not None:
        datos["sucursal"] = datos.pop("sucursal_id")
    return forward_response(request, await call_service("PATCH", f"{url_base}personal-clinico/{id}/", json=datos, headers=headers))

@api.delete("/citas/personal-clinico/{id}")
async def delete_personal_clinico(request, id: int):
    #elimina personal clinico por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    return forward_response(request, await call_service("DELETE", f"{url_base}personal-clinico/{id}/", headers=headers))


# --- CRUD de Personal Especialidad ---

@api.get("/citas/personal-especialidades")
async def list_personal_especialidades(request):
    #intentar leer de cache
    cache_key = "citas:personal-especialidades"
    cached = cache.get(cache_key)
    if cached:
        return cached
    #lista todas las relaciones personal-especialidades
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    res = await call_service("GET", f"{url_base}personal-especialidades/", headers=headers)
    res_final = unwrap_or_error(request, res)
    if isinstance(res_final, list) or (isinstance(res_final, dict) and "error" not in res_final):
        #guardar en cache por 5 minutos
        cache.set(cache_key, res_final, expire_seconds=300)
    return res_final

@api.post("/citas/personal-especialidades")
async def create_personal_especialidad(request, payload: PersonalEspecialidadCRUDSchema):
    #crea una relacion personal-especialidad
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    #mapear relaciones personal y especialidad
    if "personal_id" in datos and datos["personal_id"] is not None:
        datos["personal"] = datos.pop("personal_id")
    if "especialidad_id" in datos and datos["especialidad_id"] is not None:
        datos["especialidad"] = datos.pop("especialidad_id")
    return forward_response(request, await call_service("POST", f"{url_base}personal-especialidades/", json=datos, headers=headers))

@api.get("/citas/personal-especialidades/{id}")
async def get_personal_especialidad(request, id: int):
    #obtiene relacion personal-especialidad por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    return forward_response(request, await call_service("GET", f"{url_base}personal-especialidades/{id}/", headers=headers))

@api.put("/citas/personal-especialidades/{id}")
async def update_personal_especialidad(request, id: int, payload: PersonalEspecialidadCRUDSchema):
    #actualiza relacion personal-especialidad por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    #mapear relaciones personal y especialidad
    if "personal_id" in datos and datos["personal_id"] is not None:
        datos["personal"] = datos.pop("personal_id")
    if "especialidad_id" in datos and datos["especialidad_id"] is not None:
        datos["especialidad"] = datos.pop("especialidad_id")
    return forward_response(request, await call_service("PUT", f"{url_base}personal-especialidades/{id}/", json=datos, headers=headers))

@api.patch("/citas/personal-especialidades/{id}")
async def patch_personal_especialidad(request, id: int, payload: PersonalEspecialidadCRUDSchema):
    #actualiza parcialmente relacion personal-especialidad
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    #mapear relaciones personal y especialidad
    if "personal_id" in datos and datos["personal_id"] is not None:
        datos["personal"] = datos.pop("personal_id")
    if "especialidad_id" in datos and datos["especialidad_id"] is not None:
        datos["especialidad"] = datos.pop("especialidad_id")
    return forward_response(request, await call_service("PATCH", f"{url_base}personal-especialidades/{id}/", json=datos, headers=headers))

@api.delete("/citas/personal-especialidades/{id}")
async def delete_personal_especialidad(request, id: int):
    #elimina relacion personal-especialidad por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    return forward_response(request, await call_service("DELETE", f"{url_base}personal-especialidades/{id}/", headers=headers))


# --- CRUD de Procedimientos Tipo ---

@api.get("/citas/procedimientos-tipo")
async def list_procedimientos_tipo(request):
    #intentar leer de cache
    cache_key = "citas:procedimientos-tipo"
    cached = cache.get(cache_key)
    if cached:
        return cached
    #lista todos los procedimientos tipo
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    res = await call_service("GET", f"{url_base}procedimientos-tipo/", headers=headers)
    res_final = unwrap_or_error(request, res)
    if isinstance(res_final, list) or (isinstance(res_final, dict) and "error" not in res_final):
        #guardar en cache por 5 minutos
        cache.set(cache_key, res_final, expire_seconds=300)
    return res_final

@api.post("/citas/procedimientos-tipo")
async def create_procedimiento_tipo(request, payload: ProcedimientoTipoCRUDSchema):
    #crea nuevo procedimiento tipo
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    #mapear relacion especialidad
    if "especialidad_id" in datos and datos["especialidad_id"] is not None:
        datos["especialidad"] = datos.pop("especialidad_id")
    return forward_response(request, await call_service("POST", f"{url_base}procedimientos-tipo/", json=datos, headers=headers))

@api.get("/citas/procedimientos-tipo/{id}")
async def get_procedimiento_tipo(request, id: int):
    #obtiene procedimiento tipo por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    return forward_response(request, await call_service("GET", f"{url_base}procedimientos-tipo/{id}/", headers=headers))

@api.put("/citas/procedimientos-tipo/{id}")
async def update_procedimiento_tipo(request, id: int, payload: ProcedimientoTipoCRUDSchema):
    #actualiza procedimiento tipo por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    #mapear relacion especialidad
    if "especialidad_id" in datos and datos["especialidad_id"] is not None:
        datos["especialidad"] = datos.pop("especialidad_id")
    return forward_response(request, await call_service("PUT", f"{url_base}procedimientos-tipo/{id}/", json=datos, headers=headers))

@api.patch("/citas/procedimientos-tipo/{id}")
async def patch_procedimiento_tipo(request, id: int, payload: ProcedimientoTipoCRUDSchema):
    #actualiza parcialmente procedimiento tipo
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    #mapear relacion especialidad
    if "especialidad_id" in datos and datos["especialidad_id"] is not None:
        datos["especialidad"] = datos.pop("especialidad_id")
    return forward_response(request, await call_service("PATCH", f"{url_base}procedimientos-tipo/{id}/", json=datos, headers=headers))

@api.delete("/citas/procedimientos-tipo/{id}")
async def delete_procedimiento_tipo(request, id: int):
    #elimina procedimiento tipo por id
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    return forward_response(request, await call_service("DELETE", f"{url_base}procedimientos-tipo/{id}/", headers=headers))

@api.get("/citas/lista-espera")
async def get_lista_espera_api(request, estado: str = None):
    token = get_token(request)
    user_data = await obtener_usuario_desde_token(token) if token else None

    url_base = os.getenv("CITAS_SERVICE_URL")
    query_params = []
    if estado:
        query_params.append(f"estado={estado}")

    if user_data and int(user_data.get("rol_id") or 0) == 3:
        query_params.append(f"paciente_id={user_data.get('id')}")

    query_str = "?" + "&".join(query_params) if query_params else ""
    url = f"{url_base}lista-espera/{query_str}"
    headers = {"Authorization": token} if token else {}
    data = await call_service("GET", url, headers=headers)

    if isinstance(data, dict) and "error" in data:
        return api.create_response(request, data, status=data.get("status_code", 400))

    lista = unwrap_or_error(request, data)

    #filtrar si es paciente
    if user_data and int(user_data.get("rol_id") or 0) == 3:
        paciente_id = int(user_data.get("id") or 0)
        lista = [item for item in lista if int(item.get("paciente_id") or 0) == paciente_id]
    
    catalogos_data = await citas_client.get_catalogos()
    especialidades = catalogos_data.get("especialidades", [])
    sucursales = catalogos_data.get("sucursales", [])
    
    especialidades_map = {e.get("id"): e.get("nombre") for e in especialidades}
    sucursales_map = {s.get("id"): s.get("nombre") for s in sucursales}
    
    paciente_ids = list(set([item.get("paciente_id") for item in lista if item.get("paciente_id")]))
    pacientes_map = {}
    if paciente_ids:
        tasks = [auth_client.get_user_data(pid, token) for pid in paciente_ids]
        users_data = await asyncio.gather(*tasks, return_exceptions=True)
        pacientes_map = {pid: u_data for pid, u_data in zip(paciente_ids, users_data) if isinstance(u_data, dict) and "error" not in u_data}
        
    lista_enriquecida = []
    for item in lista:
        u_data = pacientes_map.get(item.get("paciente_id"), {})
        nombre_completo = f"{u_data.get('first_name', '')} {u_data.get('last_name', '')}".strip() or u_data.get("username", "Paciente Desconocido")
        item["paciente_nombre"] = nombre_completo
        item["paciente_rut"] = u_data.get("rut") or "---"
        item["paciente_email"] = u_data.get("email") or "---"
        item["paciente_telefono"] = u_data.get("telefono") or "---"
        item["especialidad_nombre"] = especialidades_map.get(item.get("especialidad"), "Especialidad Desconocida")
        item["sucursal_nombre"] = sucursales_map.get(item.get("sucursal"), "Cualquier Sede")
        lista_enriquecida.append(item)
        
    return lista_enriquecida

@api.delete("/citas/lista-espera/{espera_id}")
async def eliminar_lista_espera_api(request, espera_id: int):
    token = get_token(request)
    url_base = os.getenv("CITAS_SERVICE_URL")
    url = f"{url_base}lista-espera/{espera_id}/"
    headers = {"Authorization": token} if token else {}
    data = await call_service("DELETE", url, headers=headers)
    return data


class CorreoGenericoSchema(Schema):
    to: str
    subject: str
    html: str
    attachments: list = None


class ResumenAtencionSchema(Schema):
    datos_cita: dict
    medicamentos: list = []
    tiene_receta: bool
    firma_base64: str = None
    imagen_receta: str = None


class ConfirmacionReservaSchema(Schema):
    datos: dict


class CancelacionCitaSchema(Schema):
    datos: dict
    cancelado_por_admin: bool = False


class AsignacionListaEsperaSchema(Schema):
    datos: dict


class RespuestaContactoSchema(Schema):
    datos: dict


class Base64UploadSchema(Schema): 
    base64_data: str
    bucket: str = "firmas-privadas"



#contactos
@api.get("/contactos")
async def list_contactos(request):
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    res = await call_service("GET", f"{url_base}contactos/", headers=headers)
    return unwrap_or_error(request, res)

@api.post("/contactos")
async def create_contacto(request, payload: ContactoSchema):
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    return forward_response(request, await call_service("POST", f"{url_base}contactos/", json=datos, headers=headers))

@api.get("/contactos/{contacto_id}")
async def get_contacto(request, contacto_id: int):
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    return forward_response(request, await call_service("GET", f"{url_base}contactos/{contacto_id}/", headers=headers))

@api.put("/contactos/{contacto_id}")
async def update_contacto(request, contacto_id: int, payload: ContactoSchema):
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    return forward_response(request, await call_service("PUT", f"{url_base}contactos/{contacto_id}/", json=datos, headers=headers))

@api.patch("/contactos/{contacto_id}")
async def patch_contacto(request, contacto_id: int, payload: ContactoSchema):
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    datos = payload.dict(exclude_unset=True)
    return forward_response(request, await call_service("PATCH", f"{url_base}contactos/{contacto_id}/", json=datos, headers=headers))

@api.delete("/contactos/{contacto_id}")
async def delete_contacto(request, contacto_id: int):
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    return forward_response(request, await call_service("DELETE", f"{url_base}contactos/{contacto_id}/", headers=headers))


#horarios
@api.get("/horarios")
async def list_horarios(request, medico_id: int = None):
    url_base = os.getenv("CITAS_SERVICE_URL")
    params = {}
    if medico_id:
        token = get_token(request)
        headers = {"Authorization": token} if token else {}
        personal_res = await call_service("GET", f"{url_base}personal-clinico/?usuario_id={medico_id}", headers=headers)
        personal_list = extract_results(personal_res)
        if isinstance(personal_list, list) and len(personal_list) > 0:
            personal_id = personal_list[0].get("id")
            params["personal_id"] = personal_id
        else:
            # Fallback: create personal-clinico record if user exists in service_auth
            user_data = await auth_client.get_user_data(medico_id, token)
            if user_data and "error" not in user_data:
                pc_payload = {
                    "usuario_id": medico_id,
                    "sucursal": 1,
                    "registro_profesional": f"REG-{medico_id}",
                    "activo": True
                }
                pc_res = await call_service("POST", f"{url_base}personal-clinico/", json=pc_payload, headers=headers)
                if pc_res and "id" in pc_res:
                    params["personal_id"] = pc_res.get("id")
                else:
                    return []
            else:
                return []
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    query_str = f"?personal_id={params['personal_id']}" if "personal_id" in params else ""
    res = await call_service("GET", f"{url_base}horarios/{query_str}", headers=headers)
    res = unwrap_or_error(request, res)
    res_list = extract_results(res)
    if isinstance(res_list, list):
        for h in res_list:
            h["medico_id"] = medico_id
            h["sede_id"] = h.get("sucursal")
        return res_list
    return res_list


@api.post("/horarios")
async def create_horario(request, payload: HorarioSchema):
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    personal_res = await call_service("GET", f"{url_base}personal-clinico/?usuario_id={payload.medico_id}", headers=headers)
    personal_list = extract_results(personal_res)
    if isinstance(personal_list, list) and len(personal_list) > 0:
        personal_id = personal_list[0].get("id")
    else:
        # Fallback: create personal-clinico record if user exists in service_auth
        user_data = await auth_client.get_user_data(payload.medico_id, token)
        if user_data and "error" not in user_data:
            pc_payload = {
                "usuario_id": payload.medico_id,
                "sucursal": payload.sede_id or 1,
                "registro_profesional": f"REG-{payload.medico_id}",
                "activo": True
            }
            pc_res = await call_service("POST", f"{url_base}personal-clinico/", json=pc_payload, headers=headers)
            if pc_res and "id" in pc_res:
                personal_id = pc_res.get("id")
            else:
                return api.create_response(request, {"error": "No se pudo crear el perfil clinico para el medico"}, status=400)
        else:
            return api.create_response(request, {"error": "Medico no encontrado"}, status=404)
    
    datos = {
        "personal": personal_id,
        "sucursal": payload.sede_id,
        "dia_semana": payload.dia_semana,
        "hora_inicio": payload.hora_inicio,
        "hora_fin": payload.hora_fin
    }
    res = await call_service("POST", f"{url_base}horarios/", json=datos, headers=headers)
    if isinstance(res, dict) and "id" in res:
        res["medico_id"] = payload.medico_id
        res["sede_id"] = payload.sede_id
    return res

@api.delete("/horarios/{horario_id}")
async def delete_horario(request, horario_id: int):
    url_base = os.getenv("CITAS_SERVICE_URL")
    token = get_token(request)
    headers = {"Authorization": token} if token else {}
    return forward_response(request, await call_service("DELETE", f"{url_base}horarios/{horario_id}/", headers=headers))



#endpoints de envio de correos mediante resend
#estos endpoints permiten delegar el envio de correos al bff

@api.post("/emails/enviar-generico")
async def enviar_correo_generico_api(request, payload: CorreoGenericoSchema):
    #envia un correo generico con los parametros entregados
    try:
        resultado = resend_service.enviar_correo(
            destinatario=payload.to,
            asunto=payload.subject,
            html=payload.html,
            adjuntos=payload.attachments
        )
        return resultado
    except Exception as e:
        return api.create_response(request, {"error": str(e)}, status=500)


@api.post("/emails/resumen-atencion")
async def enviar_resumen_atencion_api(request, payload: ResumenAtencionSchema):
    #envia el resumen de la cita medica con sus medicamentos y firmas
    try:
        resultado = resend_service.enviar_resumen_atencion(
            datos_cita=payload.datos_cita,
            medicamentos=payload.medicamentos,
            tiene_receta=payload.tiene_receta,
            firma_base64=payload.firma_base64,
            imagen_receta=payload.imagen_receta
        )
        return resultado
    except Exception as e:
        return api.create_response(request, {"error": str(e)}, status=500)


@api.post("/emails/confirmacion-reserva")
async def enviar_confirmacion_reserva_api(request, payload: ConfirmacionReservaSchema):
    #envia correo de confirmacion de reserva de cita
    try:
        resultado = resend_service.enviar_confirmacion_reserva(payload.datos)
        return resultado
    except Exception as e:
        return api.create_response(request, {"error": str(e)}, status=500)


@api.post("/emails/cancelacion-cita")
async def enviar_cancelacion_cita_api(request, payload: CancelacionCitaSchema):
    #envia correo de cancelacion de cita
    try:
        resultado = resend_service.enviar_cancelacion_cita(payload.datos, payload.cancelado_por_admin)
        return resultado
    except Exception as e:
        return api.create_response(request, {"error": str(e)}, status=500)


@api.post("/emails/asignacion-lista-espera")
async def enviar_asignacion_lista_espera_api(request, payload: AsignacionListaEsperaSchema):
    #envia correo de asignacion desde lista de espera
    try:
        resultado = resend_service.enviar_asignacion_lista_espera(payload.datos)
        return resultado
    except Exception as e:
        return api.create_response(request, {"error": str(e)}, status=500)


@api.post("/emails/respuesta-contacto")
async def enviar_respuesta_contacto_api(request, payload: RespuestaContactoSchema):
    #envia correo con respuesta a mensaje de contacto
    try:
        resultado = resend_service.enviar_respuesta_contacto(payload.datos)
        return resultado
    except Exception as e:
        return api.create_response(request, {"error": str(e)}, status=500)


@api.get("/storage/render/{bucket}/{filename}")
async def render_private_file(request, bucket: str, filename: str):
    #proxy para servir archivos
    supabase_url = os.getenv("SUPABASE_URL") or os.getenv("VITE_SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_ANON_KEY") or os.getenv("VITE_SUPABASE_ANON_KEY")

    if not supabase_url or not supabase_key:
        return api.create_response(request, {"error": "Supabase no configurado"}, status=500)

    url = f"{supabase_url.rstrip('/')}/storage/v1/object/{bucket}/{filename}"
    headers = {
        "Authorization": f"Bearer {supabase_key}"
    }

    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=headers)

    if response.status_code != 200:
        return api.create_response(request, {"error": "Archivo no encontrado"}, status=response.status_code)

    from django.http import HttpResponse
    return HttpResponse(response.content, content_type=response.headers.get("content-type", "image/png"))


@api.post("/storage/upload")
async def upload_file_api(request, file: UploadedFile = File(...), bucket: str = "archivos-publicos"):
    #endpoint para subir archivo
    supabase_url = os.getenv("SUPABASE_URL") or os.getenv("VITE_SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_ANON_KEY") or os.getenv("VITE_SUPABASE_ANON_KEY")

    if not supabase_url or not supabase_key:
        #simular subida
        logger.warning("supabase no configurado en backend. devolviendo placeholder.")
        return {"url": "https://cdn-icons-png.flaticon.com/512/3774/3774299.png"}

    try:
        #generar nombre unico de archivo
        ext = file.name.split(".")[-1] if "." in file.name else "bin"
        filename = f"{uuid.uuid4()}.{ext}"

        #subir archivo
        url = f"{supabase_url.rstrip('/')}/storage/v1/object/{bucket}/{filename}"
        headers = {
            "Authorization": f"Bearer {supabase_key}",
            "Content-Type": file.content_type or "application/octet-stream"
        }

        #utilizar httpx asincrono
        async with httpx.AsyncClient() as client:
            response = await client.post(url, content=file.read(), headers=headers)
        
        if response.status_code != 200:
            raise Exception(f"error de supabase: {response.text}")

        #obtener url publica
        if bucket == "firmas-privadas":
            base_uri = request.build_absolute_uri('/')
            public_url = f"{base_uri.rstrip('/')}/api/v1/storage/render/{bucket}/{filename}"
        else:
            public_url = f"{supabase_url.rstrip('/')}/storage/v1/object/public/{bucket}/{filename}"
        return {"url": public_url}
    except Exception as e:
        logger.error(f"error al subir archivo: {str(e)}")
        return api.create_response(request, {"error": str(e)}, status=500)



@api.post("/storage/upload-base64")
async def upload_base64_api(request, payload: Base64UploadSchema):
    #endpoint para subir base64
    supabase_url = os.getenv("SUPABASE_URL") or os.getenv("VITE_SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_ANON_KEY") or os.getenv("VITE_SUPABASE_ANON_KEY")

    if not supabase_url or not supabase_key:
        #devolver base64 original
        logger.warning("supabase no configurado en backend. devolviendo base64 original.")
        return {"url": payload.base64_data}

    try: 
        base64_str = payload.base64_data
        if "," in base64_str:
            base64_str = base64_str.split(",")[1]

        import base64
        file_data = base64.b64decode(base64_str)
        filename = f"firma_{uuid.uuid4()}.png"

        #subir archivo
        url = f"{supabase_url.rstrip('/')}/storage/v1/object/{payload.bucket}/{filename}"
        headers = {
            "Authorization": f"Bearer {supabase_key}",
            "Content-Type": "image/png"
        }

        #utilizar httpx asincrono
        async with httpx.AsyncClient() as client:
            response = await client.post(url, content=file_data, headers=headers)
        
        if response.status_code != 200:
            raise Exception(f"error de supabase: {response.text}")

        #obtener url publica
        if payload.bucket == "firmas-privadas":
            base_uri = request.build_absolute_uri('/')
            public_url = f"{base_uri.rstrip('/')}/api/v1/storage/render/{payload.bucket}/{filename}"
        else:
            public_url = f"{supabase_url.rstrip('/')}/storage/v1/object/public/{payload.bucket}/{filename}"
        return {"url": public_url}
    except Exception as e:
        logger.error(f"error al subir base64: {str(e)}")
        return api.create_response(request, {"error": str(e)}, status=500)

