from ninja import NinjaAPI, Schema
from ninja.responses import Response
from .services.profile_orchestrator import obtener_perfil_medico_completo
from .cliente import citas_client, auth_client, ficha_client
class PacienteSchema(Schema):
    nombre: str = ""
    rut: str = ""

class PerfilMedicoSchema(Schema):
    id_usuario: int
    paciente: dict = {}
    ficha_medica: dict = None
    citas: list = []

class RegistroSchema(Schema):
    username: str
    password: str
    first_name: str
    last_name: str
    email: str
    rut: str
    telefono: str = ""
    fecha_nacimiento: str = ""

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
    # Llamamos directamente al ms-citas para obtener el detalle fresco
    import os
    url = os.getenv("CITAS_SERVICE_URL") or "http://service-citas:8003/api/citas/"
    async with __import__('httpx').AsyncClient() as client:
        try:
            # El router de ms-citas tiene el recurso en /citas/
            r = await client.get(f"{url}citas/{cita_id}/", headers={"Authorization": token} if token else {}, timeout=3.0)
            if r.status_code == 200:
                return r.json()
            return api.create_response(request, {"error": "Cita no encontrada"}, status=404)
        except Exception as e:
            return api.create_response(request, {"error": str(e)}, status=500)

@api.get("/catalogos")
async def catalogos(request):
    import asyncio
    # devuelve las sucursales especialidades y medicos
    data = await citas_client.get_catalogos()
    medicos = data.get("medicos", [])
    
    # Extraer todos los IDs de usuario de los médicos
    usuario_ids = [med.get("usuario_id") for med in medicos if med.get("usuario_id")]
    
    users_map = {}
    if usuario_ids:
        # Extraer token de la request si existe para autorizar la petición al auth_client
        token = request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None)
        
        # Peticiones concurrentes para mejor rendimiento
        tasks = [auth_client.get_user_data(uid, token) for uid in usuario_ids]
        users_data_list = await asyncio.gather(*tasks, return_exceptions=True)
        
        users_map = {uid: u_data for uid, u_data in zip(usuario_ids, users_data_list) if isinstance(u_data, dict) and "error" not in u_data}
        
    # Asignar nombres a todos los médicos, incluso si no tienen usuario_id
    for med in medicos:
        u_id = med.get("usuario_id")
        if u_id and u_id in users_map:
            u_data = users_map[u_id]
            nombre_completo = f"{u_data.get('first_name', '')} {u_data.get('last_name', '')}".strip()
            med["nombre_completo"] = nombre_completo if nombre_completo else u_data.get('username')
            med["email"] = u_data.get("email")
            med["foto"] = u_data.get("foto") or "https://cdn-icons-png.flaticon.com/512/3774/3774299.png"
        else:
            nombre_bd = med.get("nombre") or med.get("nombre_completo") or med.get("first_name")
            if nombre_bd:
                med["nombre_completo"] = f"Dr(a). {nombre_bd}"
            else:
                med["nombre_completo"] = f"Dr(a). Médico Asistencial #{med.get('id', '')}"
            med["foto"] = med.get("foto") or med.get("img") or "https://cdn-icons-png.flaticon.com/512/3774/3774299.png"
    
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
            pass # Continuamos para intentar loguear al usuario de todos modos

    # AUTO-LOGIN para devolver el token JWT y mantener la sesión activa
    credenciales = {"email": datos["email"], "password": datos["password"]}
    login_res = await auth_client.login_usuario(credenciales)
    
    if "error" not in login_res:
        access_token = login_res.get("access")
        refresh_token = login_res.get("refresh")
        
        response = api.create_response(request, {
            "mensaje": "Registro exitoso", 
            "user": user_res, 
            "access_token_para_decode": access_token
        }, status=200)
        
        response.set_cookie("access_token", access_token, httponly=True, samesite="Lax", max_age=3600)
        response.set_cookie("refresh_token", refresh_token, httponly=True, samesite="Lax", max_age=86400)
        return response

    return {"mensaje": "Registro exitoso", "user": user_res}

@api.get("/citas/disponibilidad")
async def consultar_disponibilidad(request, personal_id: int):
    #obtiene la disponibilidad de un medico específico
    return await citas_client.get_disponibilidad(personal_id)


#reserva una nueva cita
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
    
    # Enriquecer citas con nombres de pacientes
    citas_enriquecidas = []
    
    # Para evitar múltiples llamadas secuenciales, intentamos obtener datos de pacientes de forma eficiente
    paciente_ids = list(set([c.get("paciente_id") for c in citas]))
    pacientes_map = {}
    
    # Obtener datos de cada paciente
    for p_id in paciente_ids:
        u_data = await auth_client.get_user_data(p_id, token)
        if u_data:
            pacientes_map[p_id] = f"{u_data.get('first_name', '')} {u_data.get('last_name', '')}".strip() or u_data.get('username')
    
    comp_count = 0
    pend_count = 0

    for c in citas:
        # Añadir nombre del paciente si existe en el mapa
        c["paciente"] = pacientes_map.get(c.get("paciente_id"), f"Paciente #{c.get('paciente_id')}")
        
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
    completar: bool = True  # Si False, solo guarda sin marcar como completada


@api.patch("/citas/atender/{cita_id}")
async def atender_cita(request, cita_id: int, payload: AtenderCitaSchema):
    token = request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None)
    datos = payload.dict()

    # Llamar al endpoint con validación de ventana horaria en backend
    cita_res = await citas_client.atender_cita(
        cita_id, datos["observaciones_medicas"], datos["receta_digital"],
        token, completar=datos.get("completar", True)
    )

    if "error" in cita_res:
        status_code = cita_res.get("status_code", 400)
        if status_code == 403:
            return Response({"error": cita_res["error"]}, status=403)
        return Response({"error": "No se pudo actualizar la cita", "detalle": cita_res}, status=400)

    # Integración REAL y persistencia en FichaMedica
    import os
    base_url = os.getenv("FICHA_SERVICE_URL") or "http://service-ficha:8002/api/ficha/"
    
    async with __import__('httpx').AsyncClient() as client:
        headers = {"Authorization": token} if token else {}
        
        # 1. Obtener la Ficha Médica asociada al paciente
        ficha_id = None
        try:
            # El router de DRF registra el recurso en /ficha/
            r_get = await client.get(f"{base_url}ficha/?usuario_id={datos['paciente_id']}", headers=headers, timeout=3.0)
            if r_get.status_code == 200:
                fichas = r_get.json()
                if isinstance(fichas, list) and len(fichas) > 0:
                    ficha_id = fichas[0].get("id")
        except Exception as e:
            print(f"Error buscando ficha: {e}")

        if not ficha_id:
            # Si no existe la ficha, la creamos
            try:
                r_create = await client.post(f"{base_url}ficha/", json={"usuario_id": datos['paciente_id']}, headers=headers, timeout=3.0)
                if r_create.status_code == 201:
                    ficha_id = r_create.json().get("id")
            except Exception as e:
                print(f"Error creando ficha: {e}")

        if ficha_id:
            # 2. Procesar Alergias
            alergias_ids = []
            for alg in datos.get("alergias_nuevas", []):
                alg_str = str(alg)
                if not alg_str.isdigit():
                    try:
                        r_alg = await client.post(f"{base_url}alergia/", json={"nombre": alg_str, "tipo": "ALIMENTARIA"}, headers=headers, timeout=2.0)
                        if r_alg.status_code in [200, 201]:
                            alergias_ids.append(r_alg.json().get("id"))
                    except Exception: pass
                else:
                    alergias_ids.append(int(alg_str))

            # 2b. Asegurar que las enfermedades existan en el catálogo de ms-ficha para evitar error 400
            enfermedades_finales = []
            for cod in datos.get("enfermedades_nuevas", []):
                # Intentamos verificar si el código existe
                try:
                    # Si no existe, el slug field fallará. Podríamos intentar crearlas al vuelo si fuera necesario, 
                    # pero por ahora simplemente pasamos el código.
                    enfermedades_finales.append(str(cod))
                except Exception: pass

            # 3. Sincronización de Ficha
            ficha_payload = {
                "enfermedades": enfermedades_finales,
                "alergias_ids": alergias_ids,
                "antecedentes_familiares": datos.get("antecedentes_familiares", ""),
                "antecedentes_personales": datos.get("antecedentes_personales", "")
            }

            # 4. Patch final a ms-ficha
            try:
                r_patch = await client.patch(f"{base_url}ficha/{ficha_id}/", json=ficha_payload, headers=headers, timeout=3.0)
                if r_patch.status_code not in [200, 204]:
                    error_detail = r_patch.text
                    print(f"ERROR MS-FICHA ({r_patch.status_code}): {error_detail}")
                    # Si falla por el campo nuevo, es señal de que faltan migraciones
                    if "no such column" in error_detail.lower() or "antecedentes_personales" in error_detail:
                        return api.create_response(request, {"error": "Error de base de datos en ms-ficha. ¿Ejecutaste las migraciones?", "detalle": error_detail}, status=500)
                    return api.create_response(request, {"error": "Fallo al guardar datos clínicos", "detalle": error_detail}, status=r_patch.status_code)
            except Exception as e:
                print(f"Error de conexión con ms-ficha: {e}")
                return api.create_response(request, {"error": "No hay conexión con el servicio de fichas"}, status=503)

    return {"mensaje": "Guardado con éxito", "cita": cita_res}

@api.get("/ficha/medicamentos")
async def listar_medicamentos(request):
    """Catálogo de medicamentos disponibles para recetar."""
    import os
    url = os.getenv("FICHA_SERVICE_URL") or getattr(ficha_client, "FICHA_SERVICE_URL", "http://localhost:8002/api/v1/")
    async with __import__('httpx').AsyncClient() as client:
        try:
            r = await client.get(f"{url}medicamentos/", timeout=3.0)
            if r.status_code == 200:
                return r.json()
            return []
        except Exception:
            return []

@api.get("/ficha/enfermedades")
async def listar_enfermedades(request):
    """Catálogo de enfermedades CIE-10."""
    import os
    url = os.getenv("FICHA_SERVICE_URL") or getattr(ficha_client, "FICHA_SERVICE_URL", "http://localhost:8002/api/v1/")
    async with __import__('httpx').AsyncClient() as client:
        try:
            r = await client.get(f"{url}enfermedades/", timeout=3.0)
            if r.status_code == 200:
                return r.json()
            return []
        except Exception:
            return []

@api.get("/ficha/alergias")
async def listar_alergias(request):
    """Catálogo de alergias."""
    import os
    url = os.getenv("FICHA_SERVICE_URL") or getattr(ficha_client, "FICHA_SERVICE_URL", "http://localhost:8002/api/v1/")
    async with __import__('httpx').AsyncClient() as client:
        try:
            r = await client.get(f"{url}alergia/", timeout=3.0)
            if r.status_code == 200:
                return r.json()
            return []
        except Exception:
            return []

@api.get("/auth/usuario/{usuario_id}")
async def get_usuario(request, usuario_id: int):
    """Obtiene los datos de un usuario por su ID."""
    token = request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None)
    data = await auth_client.get_user_data(usuario_id, token)
    if data and "error" not in data:
        return data
    return api.create_response(request, {"error": "Usuario no encontrado o no autorizado"}, status=404)
