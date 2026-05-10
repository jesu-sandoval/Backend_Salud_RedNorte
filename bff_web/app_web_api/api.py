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
    #llamamos directamente al ms-citas para obtener el detalle 
    import os
    url = os.getenv("CITAS_SERVICE_URL") or "http://service-citas:8003/api/citas/"
    async with __import__('httpx').AsyncClient() as client:
        try:
            # El router de ms-citas tiene el recurso en /citas/
            r = await client.get(f"{url}citas/{cita_id}/", headers={"Authorization": token} if token else {}, timeout=10.0)
            if r.status_code == 200:
                return r.json()
            return api.create_response(request, {"error": "Cita no encontrada"}, status=404)
        except Exception as e:
            return api.create_response(request, {"error": str(e)}, status=500)

@api.get("/catalogos")
async def catalogos(request):
    import asyncio
    #devuelve las sucursales especialidades y medicos
    data = await citas_client.get_catalogos()
    medicos = data.get("medicos", [])
    #extraer todos los IDs de usuario de los meedicos
    usuario_ids = [med.get("usuario_id") for med in medicos if med.get("usuario_id")]
    
    users_map = {}
    if usuario_ids: 
        token = request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None) 
        tasks = [auth_client.get_user_data(uid, token) for uid in usuario_ids]
        users_data_list = await asyncio.gather(*tasks, return_exceptions=True)
        
        users_map = {uid: u_data for uid, u_data in zip(usuario_ids, users_data_list) if isinstance(u_data, dict) and "error" not in u_data}
        
    #asignar nombres a todos los medicos 
    for med in medicos:
        u_id = med.get("usuario_id")
        #intentar con datos de Auth 
        if u_id and u_id in users_map:
            u_data = users_map[u_id]
            med["first_name"] = u_data.get('first_name', '')
            med["last_name"] = u_data.get('last_name', '')
            nombre_auth = f"{med['first_name']} {med['last_name']}".strip()
            med["nombre_completo"] = nombre_auth if nombre_auth else u_data.get('username')
            med["foto"] = u_data.get("foto") or "https://cdn-icons-png.flaticon.com/512/3774/3774299.png"
        else:
            #usar nombre guardado en ms_citas 
            nombre_bd = med.get("nombre") or med.get("nombre_completo") or med.get("first_name")
            if nombre_bd:
                med["nombre_completo"] = f"Dr(a). {nombre_bd}"
            else:
                med["nombre_completo"] = f"Especialista #{med.get('id', '')}"
            med["foto"] = med.get("foto") or "https://cdn-icons-png.flaticon.com/512/3774/3774299.png"
            #asegurar que first_name exista para evitar fallos en el front
            med["first_name"] = med["nombre_completo"]
            med["last_name"] = ""
    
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
    # 1. Creación del usuario en ms-auth
    datos = payload.dict()
    import time
    start_time = time.time()
    
    try:
        print(f"DEBUG: [1/3] Iniciando creación de usuario para {datos.get('email')}...")
        user_res = await auth_client.crear_usuario(datos)
        print(f"DEBUG: [1/3] Usuario creado en {time.time() - start_time:.2f}s. Respuesta: {user_res}")
        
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

    # 2. Creación de la ficha médica (Opcional/Secundario)
    try:
        if usuario_id:
            print(f"DEBUG: [2/3] Creando ficha médica para ID {usuario_id}...")
            f_start = time.time()
            # Le damos un timeout corto para no bloquear el registro
            ficha_res = await ficha_client.crear_ficha(usuario_id)
            print(f"DEBUG: [2/3] Ficha médica procesada en {time.time() - f_start:.2f}s.")
    except Exception as e:
        print(f"AVISO: Error no crítico creando ficha: {str(e)}")

    # 3. AUTO-LOGIN (Opcional/Secundario)
    try:
        print(f"DEBUG: [3/3] Intentando auto-login...")
        l_start = time.time()
        credenciales = {"email": datos.get("email"), "password": datos.get("password")}
        login_res = await auth_client.login_usuario(credenciales)
        print(f"DEBUG: [3/3] Auto-login procesado en {time.time() - l_start:.2f}s.")
        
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
        print(f"AVISO: Error en auto-login: {str(e)}")

    # Si llegamos aquí, el usuario se creó pero el login automático falló o fue lento
    print(f"DEBUG: Registro completado con éxito parcial en {time.time() - start_time:.2f}s.")
    return api.create_response(request, {
        "mensaje": "Cuenta creada con éxito. Por favor, inicie sesión.", 
        "user": user_res
    }, status=201)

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
    citas_enriquecidas = [] 
    paciente_ids = list(set([c.get("paciente_id") for c in citas]))
    pacientes_map = {} 
    for p_id in paciente_ids:
        u_data = await auth_client.get_user_data(p_id, token)
        if u_data:
            pacientes_map[p_id] = {
                "nombre": f"{u_data.get('first_name', '')} {u_data.get('last_name', '')}".strip() or u_data.get('username'),
                "email_auth": u_data.get('email'),
                "rut_auth": u_data.get('rut')
            }
    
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
    # Lógica de sincronización clínica
    ficha_payload = {}
    try:
        async with __import__('httpx').AsyncClient() as client:
            # En comunicación interna service-to-service, no enviamos el token para evitar fallos de firma JWT
            internal_headers = {} 
            
            # 1. Obtener o crear Ficha Médica
            ficha_id = None
            try:
                r_get = await client.get(f"{base_url}ficha/?usuario_id={datos['paciente_id']}", headers=internal_headers, timeout=10.0)
                if r_get.status_code == 200:
                    fichas = r_get.json()
                    if isinstance(fichas, list) and len(fichas) > 0:
                        ficha_id = fichas[0].get("id")
            except Exception as e:
                print(f"Error buscando ficha: {e}")
            
            if not ficha_id:
                try:
                    r_create = await client.post(f"{base_url}ficha/", json={"usuario_id": datos['paciente_id']}, headers=internal_headers, timeout=10.0)
                    if r_create.status_code == 201:
                        ficha_id = r_create.json().get("id")
                    elif r_create.status_code == 400:
                        r_retry = await client.get(f"{base_url}ficha/?usuario_id={datos['paciente_id']}", headers=internal_headers, timeout=10.0)
                        if r_retry.status_code == 200:
                            fichas = r_retry.json()
                            if isinstance(fichas, list) and len(fichas) > 0:
                                ficha_id = fichas[0].get("id")
                except Exception as e:
                    print(f"Error creando ficha: {e}")

            if not ficha_id:
                # No detenemos el proceso si no se puede crear la ficha, pero informamos
                return {"mensaje": "Cita guardada, pero no se pudo crear/encontrar la ficha clínica", "cita": cita_res}

            # 2. Preparar Payload
            alergias_ids = []
            for alg in datos.get("alergias_nuevas", []):
                alg_str = str(alg)
                if not alg_str.isdigit():
                    try:
                        r_alg = await client.post(f"{base_url}alergia/", json={"nombre": alg_str, "tipo": "ALIMENTARIA"}, headers=internal_headers, timeout=5.0)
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

            # 3. Guardar en ms-ficha
            print(f"DEBUG: Sincronizando ficha {ficha_id} -> {ficha_payload}")
            r_patch = await client.patch(f"{base_url}ficha/{ficha_id}/", json=ficha_payload, headers=internal_headers, timeout=10.0)
            
            if r_patch.status_code not in [200, 201, 204]:
                print(f"FALLO MS-FICHA ({r_patch.status_code}): {r_patch.text}")
                return {"mensaje": "Cita guardada, pero hubo un problema al sincronizar la ficha", "error_ficha": r_patch.status_code, "cita": cita_res}

    except Exception as e:
        print(f"EXCEPCIÓN CRÍTICA EN SYNC CLÍNICO: {str(e)}")
        return {"mensaje": "Cita guardada, pero hubo un error inesperado en los datos clínicos", "error": str(e), "cita": cita_res}

    return {"mensaje": "Guardado con éxito", "cita": cita_res}

@api.get("/ficha/medicamentos")
async def listar_medicamentos(request):
    #obtiene la lista global de medicamentos
    import os
    url = os.getenv("FICHA_SERVICE_URL") or "http://service-ficha:8002/api/ficha/"
    async with __import__('httpx').AsyncClient() as client:
        try:
            r = await client.get(f"{url}medicamento/", timeout=10.0)
            if r.status_code == 200:
                return r.json()
            return []
        except Exception:
            return []

@api.get("/ficha/enfermedades")
async def listar_enfermedades(request):
    #obtiene el catalogo de enfermedades cie-10
    import os
    url = os.getenv("FICHA_SERVICE_URL") or "http://service-ficha:8002/api/ficha/"
    async with __import__('httpx').AsyncClient() as client:
        try:
            # la ruta correcta en ms-ficha es /enfermedades/
            r = await client.get(f"{url}enfermedades/", timeout=10.0)
            if r.status_code == 200:
                return r.json()
            return []
        except Exception:
            return []

@api.get("/ficha/alergias")
async def listar_alergias(request):
    #obtiene la lista de alergias base
    import os
    url = os.getenv("FICHA_SERVICE_URL") or "http://service-ficha:8002/api/ficha/"
    async with __import__('httpx').AsyncClient() as client:
        try:
            r = await client.get(f"{url}alergia/", timeout=10.0)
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
