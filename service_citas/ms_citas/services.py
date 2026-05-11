from django.db import transaction
from django.utils import timezone
from .models import Cita, ListaEspera, OfertaListaEspera
from .clientes import get_patient_age, get_patient_peso_riesgo
from asgiref.sync import async_to_sync
import asyncio

def calcular_prioridad(puntos_edad: int, peso_riesgo: int, horas_espera: int) -> int:
    #calcula prioridad
    return puntos_edad + (peso_riesgo * 20) + horas_espera

@transaction.atomic
def procesar_reasignacion_cupo(cita_cancelada: Cita, token: str):
    #reasigna cita cancelada
    # filtro disponibilidad
    dia_semana_str = cita_cancelada.fecha_cita.strftime("%a").upper()[:3] 
    #cambia dia a espanol 
    dias_map = {'MON': 'LUN', 'TUE': 'MAR', 'WED': 'MIE', 'THU': 'JUE', 'FRI': 'VIE', 'SAT': 'SAB', 'SUN': 'DOM'}
    dia_es = dias_map.get(dia_semana_str, dia_semana_str)

    #busca candidatos pendientes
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
        #cupo queda libre
        return

    candidatos_con_score = []
    
     
    for candidato in candidatos:
        #llama servicios externos
        edad = async_to_sync(get_patient_age)(candidato.paciente_id, token)
        peso_riesgo = async_to_sync(get_patient_peso_riesgo)(candidato.paciente_id, token)
        
        #suma puntos por edad
        puntos_edad = 50 if edad > 60 else 0
        
        #cuenta horas espera
        delta = timezone.now() - candidato.fecha_solicitud
        horas_espera = int(delta.total_seconds() // 3600)
        
        #calcula puntaje
        score = calcular_prioridad(puntos_edad, peso_riesgo, horas_espera)
        
        candidatos_con_score.append({
            'candidato': candidato,
            'score': score,
            'id': candidato.id  
        })

    if not candidatos_con_score:
        return

    #ordena candidatos
    candidatos_con_score.sort(key=lambda x: (x['score'], -x['id']), reverse=True)
    
    ganador = candidatos_con_score[0]['candidato']

    #guarda cambios 
    #reasigna cita
    cita_cancelada.paciente_id = ganador.paciente_id
    cita_cancelada.estado = 'pendiente_confirmacion'
    cita_cancelada.save()

    #actualiza candidato
    ganador.estado = 'completada'
    ganador.activo = False
    ganador.save()

    #crea oferta
    OfertaListaEspera.objects.create(
        lista_espera=ganador,
        cita_propuesta=cita_cancelada,
        fecha_expiracion=timezone.now() + timezone.timedelta(hours=24),
        estado='aceptada'
    )
