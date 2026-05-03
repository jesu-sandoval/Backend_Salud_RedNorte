from django.db import transaction
from django.utils import timezone
from .models import Cita, ListaEspera, OfertaListaEspera
from .clientes import get_patient_age, get_patient_peso_riesgo
from asgiref.sync import async_to_sync
import asyncio

def calcular_prioridad(puntos_edad: int, peso_riesgo: int, horas_espera: int) -> int:
    """
    Fórmula de RedNorte:
    Prioridad = PuntosEdad + (PesoRiesgo * 20) + HorasEspera
    """
    return puntos_edad + (peso_riesgo * 20) + horas_espera

@transaction.atomic
def procesar_reasignacion_cupo(cita_cancelada: Cita, token: str):
    """
    Se ejecuta cuando una cita es cancelada. Busca al mejor candidato en ListaEspera.
    """
    # filtro disponibilidad
    dia_semana_str = cita_cancelada.fecha_cita.strftime("%a").upper()[:3] 
    #convertir a español simplificado si es necesario 
    dias_map = {'MON': 'LUN', 'TUE': 'MAR', 'WED': 'MIE', 'THU': 'JUE', 'FRI': 'VIE', 'SAT': 'SAB', 'SUN': 'DOM'}
    dia_es = dias_map.get(dia_semana_str, dia_semana_str)

    # Filtrar candidatos que:
    # Tengan estado 'pendiente'
    #busquen la misma especialidad
    # puedan en la hora de la cita
    candidatos_base = ListaEspera.objects.filter(
        estado='pendiente',
        activo=True,
        especialidad=cita_cancelada.procedimiento_tipo.especialidad,
        hora_inicio_pref__lte=cita_cancelada.hora_cita,
        hora_fin_pref__gte=cita_cancelada.hora_cita
    )

    #filtrar por dia preferido
    candidatos = [c for c in candidatos_base if dia_es in c.dias_preferidos]

    if not candidatos:
        #no hay candidatos el cupo queda libre
        return

    candidatos_con_score = []
    
     
    for candidato in candidatos:
        #usamos async_to_sync para llamar a las funciones asíncronas de httpx
        edad = async_to_sync(get_patient_age)(candidato.paciente_id, token)
        peso_riesgo = async_to_sync(get_patient_peso_riesgo)(candidato.paciente_id, token)
        
        #puntos Edad (+50 si es > 60)
        puntos_edad = 50 if edad > 60 else 0
        
        #horas de espera
        delta = timezone.now() - candidato.fecha_solicitud
        horas_espera = int(delta.total_seconds() // 3600)
        
        #calculo de Score
        score = calcular_prioridad(puntos_edad, peso_riesgo, horas_espera)
        
        candidatos_con_score.append({
            'candidato': candidato,
            'score': score,
            'id': candidato.id  
        })

    if not candidatos_con_score:
        return

    #sort por score descendente y por ID ascendente en caso de empate
    candidatos_con_score.sort(key=lambda x: (x['score'], -x['id']), reverse=True)
    
    ganador = candidatos_con_score[0]['candidato']

    #ejecución Atomica 
    #reasignar la cita
    cita_cancelada.paciente_id = ganador.paciente_id
    cita_cancelada.estado = 'pendiente_confirmacion'
    cita_cancelada.save()

    #cambiar estado del candidato
    ganador.estado = 'completada'
    ganador.activo = False
    ganador.save()

    #generar registro en OfertaListaEspera
    OfertaListaEspera.objects.create(
        lista_espera=ganador,
        cita_propuesta=cita_cancelada,
        fecha_expiracion=timezone.now() + timezone.timedelta(hours=24),
        estado='aceptada'
    )
