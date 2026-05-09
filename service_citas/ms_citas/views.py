from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction

from .models import (
    Sucursal, Especialidad, PersonalClinico, PersonalEspecialidad,
    ProcedimientoTipo, Horario, BloqueAtencion, Cita, ListaEspera, OfertaListaEspera, Pago
)
from .serializers import (
    SucursalSerializer, EspecialidadSerializer, PersonalClinicoSerializer,
    PersonalEspecialidadSerializer, ProcedimientoTipoSerializer, HorarioSerializer,
    BloqueAtencionSerializer, CitaSerializer, ListaEsperaSerializer, OfertaListaEsperaSerializer, PagoSerializer
)
from .services import procesar_reasignacion_cupo
from .permissions import EsPersonalAutorizado

class SucursalViewSet(viewsets.ModelViewSet):
    queryset = Sucursal.objects.all()
    serializer_class = SucursalSerializer
    permission_classes = [permissions.AllowAny]

class EspecialidadViewSet(viewsets.ModelViewSet):
    queryset = Especialidad.objects.all()
    serializer_class = EspecialidadSerializer
    permission_classes = [permissions.AllowAny]

class PersonalClinicoViewSet(viewsets.ModelViewSet):
    queryset = PersonalClinico.objects.all()
    serializer_class = PersonalClinicoSerializer
    permission_classes = [permissions.AllowAny]

class PersonalEspecialidadViewSet(viewsets.ModelViewSet):
    queryset = PersonalEspecialidad.objects.all()
    serializer_class = PersonalEspecialidadSerializer
    permission_classes = [permissions.IsAuthenticated]

class ProcedimientoTipoViewSet(viewsets.ModelViewSet):
    queryset = ProcedimientoTipo.objects.all()
    serializer_class = ProcedimientoTipoSerializer
    permission_classes = [permissions.AllowAny]

class HorarioViewSet(viewsets.ModelViewSet):
    queryset = Horario.objects.all()
    serializer_class = HorarioSerializer
    permission_classes = [permissions.AllowAny]

class BloqueAtencionViewSet(viewsets.ModelViewSet):
    queryset = BloqueAtencion.objects.all()
    serializer_class = BloqueAtencionSerializer
    permission_classes = [permissions.AllowAny]


class CitaViewSet(viewsets.ModelViewSet):
    queryset = Cita.objects.all()
    serializer_class = CitaSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=True, methods=['patch'])
    def cancelar(self, request, pk=None):
      #endpoint para cancelar una cita y disparar la reasignación.
        cita = self.get_object()
        if cita.estado == 'cancelada':
            return Response({"detail": "La cita ya estaba cancelada."}, status=status.HTTP_400_BAD_REQUEST)
        #necesitamos el token para que el algoritmo pueda consultar a otros microservicios
        token = request.headers.get('Authorization', '')
        try:
            with transaction.atomic():
                #marcamos como cancelada
                cita.estado = 'cancelada'
                cita.save()
                #ejecutamos el motor de reasignacion
                procesar_reasignacion_cupo(cita, token)     
            return Response({"detail": "Cita cancelada y proceso de reasignación ejecutado."}, status=status.HTTP_200_OK)     
        except Exception as e:
            return Response({"detail": f"Error procesando la cancelación: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def disponibilidad(self, request):
        # Devuelve los bloques de atención que NO han sido reservados aún
        personal_id = request.query_params.get('personal_id')
        if not personal_id:
            return Response({"error": "Falta personal_id"}, status=status.HTTP_400_BAD_REQUEST)
        
        # Obtenemos todos los bloques del médico
        bloques = BloqueAtencion.objects.filter(personal_id=personal_id)
        
        # Obtenemos las citas ya reservadas para este médico
        citas_existentes = Cita.objects.filter(
            personal_id=personal_id, 
            estado__in=['reservada', 'completada', 'bloqueada_espera']
        )
        
        # Creamos un set de (fecha, hora) ocupados para búsqueda rápida
        ocupados = set([(c.fecha_cita, c.hora_cita) for c in citas_existentes])
        
        # Filtramos los bloques que no coincidan con una cita existente
        bloques_disponibles = [
            b for b in bloques 
            if (b.fecha, b.hora_inicio) not in ocupados
        ]
        
        fechas_disponibles = list(set([b.fecha.strftime('%Y-%m-%d') for b in bloques_disponibles]))
        
        return Response({
            "fechas_disponibles": fechas_disponibles,
            "bloques_atencion": BloqueAtencionSerializer(bloques_disponibles, many=True).data
        }, status=status.HTTP_200_OK)

class ListaEsperaViewSet(viewsets.ModelViewSet):
    queryset = ListaEspera.objects.all()
    serializer_class = ListaEsperaSerializer
    permission_classes = [permissions.IsAuthenticated]

class OfertaListaEsperaViewSet(viewsets.ModelViewSet):
    queryset = OfertaListaEspera.objects.all()
    serializer_class = OfertaListaEsperaSerializer
    permission_classes = [permissions.IsAuthenticated]

class PagoViewSet(viewsets.ModelViewSet):
    queryset = Pago.objects.all()
    serializer_class = PagoSerializer
    permission_classes = [permissions.IsAuthenticated]
