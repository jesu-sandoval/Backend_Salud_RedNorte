from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction

from .models import (
    Sucursal, Especialidad, PersonalClinico, PersonalEspecialidad,
    ProcedimientoTipo, Horario, Cita, ListaEspera, OfertaListaEspera, Pago
)
from .serializers import (
    SucursalSerializer, EspecialidadSerializer, PersonalClinicoSerializer,
    PersonalEspecialidadSerializer, ProcedimientoTipoSerializer, HorarioSerializer,
    CitaSerializer, ListaEsperaSerializer, OfertaListaEsperaSerializer, PagoSerializer
)
from .services import procesar_reasignacion_cupo
from .permissions import EsPersonalAutorizado

class SucursalViewSet(viewsets.ModelViewSet):
    queryset = Sucursal.objects.all()
    serializer_class = SucursalSerializer
    permission_classes = [permissions.IsAuthenticated]

class EspecialidadViewSet(viewsets.ModelViewSet):
    queryset = Especialidad.objects.all()
    serializer_class = EspecialidadSerializer
    permission_classes = [permissions.IsAuthenticated]

class PersonalClinicoViewSet(viewsets.ModelViewSet):
    queryset = PersonalClinico.objects.all()
    serializer_class = PersonalClinicoSerializer
    permission_classes = [permissions.IsAuthenticated]

class PersonalEspecialidadViewSet(viewsets.ModelViewSet):
    queryset = PersonalEspecialidad.objects.all()
    serializer_class = PersonalEspecialidadSerializer
    permission_classes = [permissions.IsAuthenticated]

class ProcedimientoTipoViewSet(viewsets.ModelViewSet):
    queryset = ProcedimientoTipo.objects.all()
    serializer_class = ProcedimientoTipoSerializer
    permission_classes = [permissions.IsAuthenticated]

class HorarioViewSet(viewsets.ModelViewSet):
    queryset = Horario.objects.all()
    serializer_class = HorarioSerializer
    permission_classes = [permissions.IsAuthenticated]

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

    @action(detail=False, methods=['get'])
    def disponibilidad(self, request):
    #devuelve las citas disponibles de un medico
        personal_id = request.query_params.get('personal_id')
        if not personal_id:
            return Response({"error": "Falta personal_id"}, status=status.HTTP_400_BAD_REQUEST)
        horarios = Horario.objects.filter(personal_id=personal_id)
        if not horarios.exists():
            return Response({"disponibles": []}, status=status.HTTP_200_OK)
        dias_disponibles = [h.dia_semana for h in horarios]
        return Response({"dias_semana_disponibles": dias_disponibles,"horarios_base": HorarioSerializer(horarios, many=True).data}, status=status.HTTP_200_OK)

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
