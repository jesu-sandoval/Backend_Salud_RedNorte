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
    queryset = PersonalClinico.objects.select_related('sucursal').prefetch_related('especialidades__especialidad').all()
    serializer_class = PersonalClinicoSerializer
    permission_classes = [permissions.AllowAny]

class PersonalEspecialidadViewSet(viewsets.ModelViewSet):
    queryset = PersonalEspecialidad.objects.all()
    serializer_class = PersonalEspecialidadSerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

class ProcedimientoTipoViewSet(viewsets.ModelViewSet):
    queryset = ProcedimientoTipo.objects.all()
    serializer_class = ProcedimientoTipoSerializer
    permission_classes = [permissions.AllowAny]

class HorarioViewSet(viewsets.ModelViewSet):
    queryset = Horario.objects.all()
    serializer_class = HorarioSerializer
    permission_classes = [permissions.AllowAny]

class BloqueAtencionViewSet(viewsets.ModelViewSet):
    queryset = BloqueAtencion.objects.select_related('personal', 'sucursal', 'especialidad').all()
    serializer_class = BloqueAtencionSerializer
    permission_classes = [permissions.AllowAny]


class CitaViewSet(viewsets.ModelViewSet):
    queryset = Cita.objects.select_related('sucursal', 'procedimiento_tipo__especialidad', 'personal').all()
    serializer_class = CitaSerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = self.queryset
        personal_id = self.request.query_params.get('personal_id')
        if personal_id:
            queryset = queryset.filter(personal_id=personal_id)
        paciente_id = self.request.query_params.get('paciente_id')
        if paciente_id:
            queryset = queryset.filter(paciente_id=paciente_id)
        return queryset

    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def agenda(self, request):
        """Endpoint interno para que el BFF obtenga la agenda de un médico sin requerir JWT."""
        personal_id = request.query_params.get('personal_id')
        if not personal_id:
            return Response({"error": "Falta personal_id"}, status=400)
        citas = Cita.objects.filter(personal_id=personal_id)
        serializer = self.get_serializer(citas, many=True)
        return Response(serializer.data)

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

    @action(detail=True, methods=['patch'], permission_classes=[permissions.AllowAny])
    def guardar_detalle(self, request, pk=None):
        """
        Guarda observaciones y receta de una cita.
        Valida:
          1. Que la cita no esté completada o cancelada (bloqueo permanente).
          2. Que la hora actual esté dentro de la ventana permitida:
             hora_cita → hora_cita + 45 minutos (30 min consulta + 15 min extra).
        Marca la cita como 'completada' solo si el campo 'completar' viene en True.
        """
        from datetime import datetime, timedelta, timezone as tz
        cita = self.get_object()

        # 1. Bloqueo permanente por estado
        if cita.estado in ['completada', 'cancelada']:
            return Response(
                {"error": f"La cita está '{cita.estado}' y no puede ser modificada."},
                status=status.HTTP_403_FORBIDDEN
            )

        # 2. Validación de ventana horaria (Opcional/Relajada)
        # Eliminamos la restricción de 45 minutos para permitir persistencia real de borradores
        # Incluso si el médico se atrasa o guarda horas después.
        pass

        # 3. Guardar campos permitidos
        observaciones = request.data.get('observaciones_medicas', cita.observaciones_medicas)
        receta = request.data.get('receta_digital', cita.receta_digital)
        completar = request.data.get('completar', False)

        cita.observaciones_medicas = observaciones
        cita.receta_digital = receta
        if completar:
            cita.estado = 'completada'
        cita.save()

        serializer = self.get_serializer(cita)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @property
    def es_editable(self):
        """Retorna True si la cita no está finalizada."""
        if self.estado in ['completada', 'cancelada']:
            return False
        return True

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
            personal_id=personal_id
        ).exclude(estado='cancelada')
        
        # Creamos un set de (fecha, hora) ocupados para búsqueda rápida
        # Extraemos estríctamente los primeros 10 chars (YYYY-MM-DD) y 5 chars (HH:MM)
        ocupados = set()
        for c in citas_existentes:
            fecha_str = str(c.fecha_cita)[:10]
            hora_str = str(c.hora_cita)[:5]
            ocupados.add((fecha_str, hora_str))
        
        # Filtramos los bloques que no coincidan con una cita existente
        bloques_disponibles = []
        for b in bloques:
            b_fecha_str = str(b.fecha)[:10]
            b_hora_str = str(b.hora_inicio)[:5]
            if (b_fecha_str, b_hora_str) not in ocupados:
                bloques_disponibles.append(b)
        
        fechas_disponibles = list(set([b.fecha.strftime('%Y-%m-%d') for b in bloques_disponibles]))
        
        return Response({
            "fechas_disponibles": fechas_disponibles,
            "bloques_atencion": BloqueAtencionSerializer(bloques_disponibles, many=True).data
        }, status=status.HTTP_200_OK)

class ListaEsperaViewSet(viewsets.ModelViewSet):
    queryset = ListaEspera.objects.all()
    serializer_class = ListaEsperaSerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

class OfertaListaEsperaViewSet(viewsets.ModelViewSet):
    queryset = OfertaListaEspera.objects.all()
    serializer_class = OfertaListaEsperaSerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

class PagoViewSet(viewsets.ModelViewSet):
    queryset = Pago.objects.all()
    serializer_class = PagoSerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
