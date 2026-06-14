import os, sys, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from ms_citas.models import ListaEspera, BloqueAtencion, PersonalClinico, Especialidad
from ms_citas.services import buscar_candidatos_lista_espera, obtener_dia_semana_es

#especialida
for e in Especialidad.objects.all():
    print(f"ID: {e.id}, Nombre: {e.nombre}")

import requests
#personal
for p in PersonalClinico.objects.all():
    print(f"ID: {p.id}, Usuario ID: {p.usuario_id}, Sucursal: {p.sucursal_id}")
    try:
        auth_url = os.getenv("AUTH_SERVICE_URL", "http://service-auth:8001/api/auth")
        res = requests.get(f"{auth_url}/usuario/{p.usuario_id}/")
        print("  User Info:", res.json())
    except Exception as e:
        print("  User Error:", e)
#espera
for le in ListaEspera.objects.all():
    print(f"ID: {le.id}, Paciente: {le.paciente_id}, Esp: {le.especialidad_id}, Suc: {le.sucursal_id}, Med: {le.medico_preferido_id}, Dias: {le.dias_preferidos}, Rango: {le.hora_inicio_pref} - {le.hora_fin_pref}, Estado: {le.estado}, Activo: {le.activo}")

#los bloque de aten
for b in BloqueAtencion.objects.order_by('-id')[:5]:
    print(f"ID: {b.id}, Personal: {b.personal_id}, Esp: {b.especialidad_id}, Suc: {b.sucursal_id}, Fecha: {b.fecha} ({obtener_dia_semana_es(b.fecha)}), Hora: {b.hora_inicio}-{b.hora_fin}")

#los match de bloque de atencion lo que coiciden 
latest_b = BloqueAtencion.objects.last()
if latest_b:
    print(f"Testing match for block ID {latest_b.id} ...") 
    qs = ListaEspera.objects.filter(estado='pendiente', activo=True, especialidad_id=latest_b.especialidad_id)
    print("After especialidad:", qs.count())
    qs = qs.filter(django.db.models.Q(sucursal_id=latest_b.sucursal_id) | django.db.models.Q(sucursal__isnull=True))
    print("After sucursal:", qs.count())
    
    qs = qs.filter(django.db.models.Q(medico_preferido_id=latest_b.personal_id) | django.db.models.Q(medico_preferido__isnull=True))
    print("After medico:", qs.count())
    
    qs = qs.filter(hora_inicio_pref__lte=latest_b.hora_inicio, hora_fin_pref__gte=latest_b.hora_inicio)
    print("After hora:", qs.count())
    
    candidatos = list(qs)
    dia_es = obtener_dia_semana_es(latest_b.fecha)
    print("Dia de la semana bloque:", dia_es)
    
    final_cands = []
    for c in candidatos:
        if c.dias_preferidos:
            dias_list = [d.strip().upper() for d in c.dias_preferidos.split(',') if d.strip()]
            print(f"  Cand {c.id} dias_list: {dias_list}")
            if dias_list and dia_es not in dias_list:
                print(f"  Cand {c.id} excluded because {dia_es} not in {dias_list}")
                continue
        final_cands.append(c)
        
    print("Match result for latest block:", final_cands)
