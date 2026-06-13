from django.db import transaction
from django.utils import timezone
from django.db.models import Q
from .models import Cita, ListaEspera, OfertaListaEspera, ProcedimientoTipo
from .clientes import get_patient_age, get_patient_peso_riesgo, get_patient_contact_info
from asgiref.sync import async_to_sync
import asyncio

def calcular_prioridad(puntos_edad: int, peso_riesgo: int, horas_espera: int) -> int:
    #calcula prioridad
    return puntos_edad + (peso_riesgo * 20) + horas_espera

def obtener_dia_semana_es(fecha) -> str:
    dia_semana_str = fecha.strftime("%a").upper()[:3] 
    dias_map = {'MON': 'LUN', 'TUE': 'MAR', 'WED': 'MIE', 'THU': 'JUE', 'FRI': 'VIE', 'SAT': 'SAB', 'SUN': 'DOM'}
    return dias_map.get(dia_semana_str, dia_semana_str)

def buscar_candidatos_lista_espera(especialidad_id, sucursal_id, personal_id=None, fecha=None, hora=None, token=None, excluir_lista_espera_ids=None):
    # busca candidatos en lista de espera que coincidan con la especialidad y sucursal
    candidatos_base = ListaEspera.objects.filter(
        estado='pendiente',
        activo=True,
        especialidad_id=especialidad_id
    )
    
    # Filtrar por sucursal
    candidatos_base = candidatos_base.filter(
        Q(sucursal_id=sucursal_id) | Q(sucursal__isnull=True)
    )

    # Filtrar por medico preferido (si está especificado, debe coincidir)
    if personal_id:
        candidatos_base = candidatos_base.filter(
            Q(medico_preferido_id=personal_id) | Q(medico_preferido__isnull=True)
        )

    # Filtrar por rango horario
    if hora:
        candidatos_base = candidatos_base.filter(
            hora_inicio_pref__lte=hora,
            hora_fin_pref__gte=hora
        )

    if excluir_lista_espera_ids:
        candidatos_base = candidatos_base.exclude(id__in=excluir_lista_espera_ids)

    candidatos = list(candidatos_base)
    
    # Filtrar por día de la semana
    if fecha:
        dia_es = obtener_dia_semana_es(fecha)
        candidatos_filtrados = []
        for c in candidatos:
            if c.dias_preferidos:
                dias_list = [d.strip().upper() for d in c.dias_preferidos.split(',') if d.strip()]
                if dias_list and dia_es not in dias_list:
                    continue
            candidatos_filtrados.append(c)
        candidatos = candidatos_filtrados

    if not candidatos:
        return []

    candidatos_con_score = []
    for candidato in candidatos:
        # Llama servicios externos
        edad = 0
        peso_riesgo = 0
        try:
            edad = async_to_sync(get_patient_age)(candidato.paciente_id, token)
            peso_riesgo = async_to_sync(get_patient_peso_riesgo)(candidato.paciente_id, token)
        except Exception as e:
            print(f"Error fetching patient info: {e}")
            
        puntos_edad = 50 if edad > 60 else 0
        delta = timezone.now() - candidato.fecha_solicitud
        horas_espera = int(delta.total_seconds() // 3600)
        score = calcular_prioridad(puntos_edad, peso_riesgo, horas_espera)
        
        candidatos_con_score.append({
            'candidato': candidato,
            'score': score,
            'id': candidato.id  
        })

    candidatos_con_score.sort(key=lambda x: (x['score'], -x['id']), reverse=True)
    return [c['candidato'] for c in candidatos_con_score]

@transaction.atomic
def procesar_asignacion_por_bloque(bloque, token: str):
    # Busca candidatos compatibles
    candidatos = buscar_candidatos_lista_espera(
        especialidad_id=bloque.especialidad_id,
        sucursal_id=bloque.sucursal_id,
        personal_id=bloque.personal_id,
        fecha=bloque.fecha,
        hora=bloque.hora_inicio,
        token=token
    )
    
    if not candidatos:
        return None
        
    ganador = candidatos[0]
    
    # Evitar crear cita duplicada si ya existe una cita activa para el médico, fecha y hora
    if Cita.objects.filter(
        personal=bloque.personal,
        fecha_cita=bloque.fecha,
        hora_cita=bloque.hora_inicio
    ).exclude(estado='cancelada').exists():
        return None
        
    p_info = async_to_sync(get_patient_contact_info)(ganador.paciente_id, token)
    rut = p_info.get("rut", "")
    if p_info.get("dv"):
        rut = f"{rut}-{p_info.get('dv')}"
    nombre = f"{p_info.get('first_name', '')} {p_info.get('last_name', '')}".strip()
    
    procedimiento = ganador.procedimiento_tipo
    if not procedimiento:
        procedimiento = ProcedimientoTipo.objects.filter(especialidad=bloque.especialidad).first()
        
    if not procedimiento:
        return None
        
    cita = Cita.objects.create(
        sucursal=bloque.sucursal,
        personal=bloque.personal,
        paciente_id=ganador.paciente_id,
        procedimiento_tipo=procedimiento,
        fecha_cita=bloque.fecha,
        hora_cita=bloque.hora_inicio,
        email_contacto=p_info.get("email", ""),
        telefono_contacto=p_info.get("telefono", ""),
        nombre_contacto=nombre,
        rut_contacto=rut,
        estado='pendiente_confirmacion'
    )
    
    # Incrementar intentos del candidato y marcarlo temporalmente
    ganador.intentos_oferta += 1
    ganador.estado = 'completada'
    ganador.activo = False
    ganador.save()
    
    # Crear oferta de cita
    OfertaListaEspera.objects.create(
        lista_espera=ganador,
        cita_propuesta=cita,
        fecha_expiracion=timezone.now() + timezone.timedelta(hours=24),
        estado='pendiente'
    )
    
    return cita

@transaction.atomic
def procesar_reasignacion_cupo(cita_cancelada: Cita, token: str):
    ofertas_previas = OfertaListaEspera.objects.filter(cita_propuesta=cita_cancelada)
    excluir_ids = [o.lista_espera_id for o in ofertas_previas]
    
    candidatos = buscar_candidatos_lista_espera(
        especialidad_id=cita_cancelada.procedimiento_tipo.especialidad_id,
        sucursal_id=cita_cancelada.sucursal_id,
        personal_id=cita_cancelada.personal_id,
        fecha=cita_cancelada.fecha_cita,
        hora=cita_cancelada.hora_cita,
        token=token,
        excluir_lista_espera_ids=excluir_ids
    )
    
    if not candidatos:
        return None
        
    ganador = candidatos[0]
    
    p_info = async_to_sync(get_patient_contact_info)(ganador.paciente_id, token)
    rut = p_info.get("rut", "")
    if p_info.get("dv"):
        rut = f"{rut}-{p_info.get('dv')}"
    nombre = f"{p_info.get('first_name', '')} {p_info.get('last_name', '')}".strip()
    
    cita_cancelada.paciente_id = ganador.paciente_id
    cita_cancelada.email_contacto = p_info.get("email", "")
    cita_cancelada.telefono_contacto = p_info.get("telefono", "")
    cita_cancelada.nombre_contacto = nombre
    cita_cancelada.rut_contacto = rut
    cita_cancelada.estado = 'pendiente_confirmacion'
    cita_cancelada.save()
    
    ganador.intentos_oferta += 1
    ganador.estado = 'completada'
    ganador.activo = False
    ganador.save()
    
    OfertaListaEspera.objects.create(
        lista_espera=ganador,
        cita_propuesta=cita_cancelada,
        fecha_expiracion=timezone.now() + timezone.timedelta(hours=24),
        estado='pendiente'
    )
    
    return cita_cancelada

@transaction.atomic
def confirmar_cita_paciente(cita: Cita):
    if cita.estado != 'pendiente_confirmacion':
        raise ValueError("La cita no está pendiente de confirmación.")
        
    cita.estado = 'reservada'
    cita.save()
    
    oferta = OfertaListaEspera.objects.filter(cita_propuesta=cita, estado='pendiente').last()
    if oferta:
        oferta.estado = 'aceptada'
        oferta.save()
        
        lista_espera = oferta.lista_espera
        lista_espera.estado = 'completada'
        lista_espera.activo = False
        lista_espera.save()
    return cita

@transaction.atomic
def rechazar_cita_paciente(cita: Cita, token: str):
    if cita.estado != 'pendiente_confirmacion':
        raise ValueError("La cita no está pendiente de confirmación.")
        
    cita.estado = 'cancelada'
    cita.save()
    
    oferta = OfertaListaEspera.objects.filter(cita_propuesta=cita, estado='pendiente').last()
    if oferta:
        oferta.estado = 'rechazada'
        oferta.save()
        
        lista_espera = oferta.lista_espera
        if lista_espera.intentos_oferta >= 2:
            lista_espera.estado = 'expirada'
            lista_espera.activo = False
        else:
            lista_espera.estado = 'pendiente'
            lista_espera.activo = True
        lista_espera.save()
        
    procesar_reasignacion_cupo(cita, token)
    return cita

