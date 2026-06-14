from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction

from .models import (
    Sucursal, Especialidad, PersonalClinico, PersonalEspecialidad,
    ProcedimientoTipo, Horario, BloqueAtencion, Cita, ListaEspera, OfertaListaEspera, Pago, Contacto
)
from .serializers import (
    SucursalSerializer, EspecialidadSerializer, PersonalClinicoSerializer,
    PersonalEspecialidadSerializer, ProcedimientoTipoSerializer, HorarioSerializer,
    BloqueAtencionSerializer, CitaSerializer, ListaEsperaSerializer, OfertaListaEsperaSerializer, PagoSerializer, ContactoSerializer
)
from .services import (
    procesar_reasignacion_cupo, procesar_asignacion_por_bloque,
    confirmar_cita_paciente, rechazar_cita_paciente
)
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

    def get_queryset(self):
        queryset = self.queryset
        usuario_id = self.request.query_params.get('usuario_id')
        if usuario_id:
            queryset = queryset.filter(usuario_id=usuario_id)
        return queryset

class PersonalEspecialidadViewSet(viewsets.ModelViewSet):
    queryset = PersonalEspecialidad.objects.all()
    serializer_class = PersonalEspecialidadSerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = self.queryset
        personal = self.request.query_params.get('personal')
        if personal:
            queryset = queryset.filter(personal_id=personal)
        return queryset

class ProcedimientoTipoViewSet(viewsets.ModelViewSet):
    queryset = ProcedimientoTipo.objects.all()
    serializer_class = ProcedimientoTipoSerializer
    permission_classes = [permissions.AllowAny]

class HorarioViewSet(viewsets.ModelViewSet):
    queryset = Horario.objects.all()
    serializer_class = HorarioSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = self.queryset
        personal_id = self.request.query_params.get('personal_id')
        if personal_id:
            queryset = queryset.filter(personal_id=personal_id)
        return queryset

class BloqueAtencionViewSet(viewsets.ModelViewSet):
    queryset = BloqueAtencion.objects.select_related('personal', 'sucursal', 'especialidad').all()
    serializer_class = BloqueAtencionSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        bloque = serializer.save()
        
        token = request.headers.get('Authorization', '')
        cita = procesar_asignacion_por_bloque(bloque, token)
        
        response_data = serializer.data
        if cita:
            response_data['cita_asignada'] = {
                'id': cita.id,
                'paciente_id': cita.paciente_id,
                'nombre_contacto': cita.nombre_contacto,
                'email_contacto': cita.email_contacto,
                'fecha_cita': str(cita.fecha_cita),
                'hora_cita': str(cita.hora_cita),
            }
        
        headers = self.get_success_headers(response_data)
        return Response(response_data, status=status.HTTP_201_CREATED, headers=headers)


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
        #agenda para el bff
        personal_id = request.query_params.get('personal_id')
        if not personal_id:
            return Response({"error": "Falta personal_id"}, status=400)
        citas = Cita.objects.filter(personal_id=personal_id)
        serializer = self.get_serializer(citas, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['patch'])
    def cancelar(self, request, pk=None):
      #cancela cita y reasigna
        cita = self.get_object()
        if cita.estado == 'cancelada':
            return Response({"detail": "La cita ya estaba cancelada."}, status=status.HTTP_400_BAD_REQUEST)
        #usa token para otros servicios
        token = request.headers.get('Authorization', '')
        try:
            with transaction.atomic():
                #cancela cita
                cita.estado = 'cancelada'
                cita.save()
                #ejecuta reasignacion
                procesar_reasignacion_cupo(cita, token)     
            return Response({"detail": "Cita cancelada y proceso de reasignación ejecutado."}, status=status.HTTP_200_OK)     
        except Exception as e:
            return Response({"detail": f"Error procesando la cancelación: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['patch'], url_path='confirmar_paciente')
    def confirmar_paciente(self, request, pk=None):
        cita = self.get_object()
        try:
            cita_confirmada = confirmar_cita_paciente(cita)
            serializer = self.get_serializer(cita_confirmada)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except ValueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"detail": f"Error al confirmar cita: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['patch'], url_path='rechazar_paciente')
    def rechazar_paciente(self, request, pk=None):
        cita = self.get_object()
        token = request.headers.get('Authorization', '')
        try:
            cita_rechazada = rechazar_cita_paciente(cita, token)
            serializer = self.get_serializer(cita_rechazada)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except ValueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"detail": f"Error al rechazar cita: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['patch'], permission_classes=[permissions.AllowAny])
    def guardar_detalle(self, request, pk=None):
        #guarda datos de cita
        from datetime import datetime, timedelta, timezone as tz
        cita = self.get_object()

        #valida estado
        if cita.estado in ['completada', 'cancelada']:
            return Response(
                {"error": f"La cita está '{cita.estado}' y no puede ser modificada."},
                status=status.HTTP_403_FORBIDDEN
            )

        #valida hora
        pass

        #guarda campos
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
        #valida si es editable
        if self.estado in ['completada', 'cancelada']:
            return False
        return True

    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def disponibilidad(self, request):
        #busca bloques libres
        personal_id = request.query_params.get('personal_id')
        if not personal_id:
            return Response({"error": "Falta personal_id"}, status=status.HTTP_400_BAD_REQUEST)
        
        from django.utils import timezone
        hoy = timezone.localdate()
        ahora = timezone.localtime().time()

        #busca bloques de medico en el presente o futuro
        bloques = BloqueAtencion.objects.filter(
            personal_id=personal_id,
            fecha__gte=hoy
        )
        
        #busca citas de medico
        citas_existentes = Cita.objects.filter(
            personal_id=personal_id
        ).exclude(estado='cancelada')
        
        #busca ocupados
        ocupados = set()
        for c in citas_existentes:
            fecha_str = str(c.fecha_cita)[:10]
            hora_str = str(c.hora_cita)[:5]
            ocupados.add((fecha_str, hora_str))
        
        #filtra bloques disponibles
        bloques_disponibles = []
        for b in bloques:
            #si es hoy, no mostrar si la hora de inicio ya paso
            if b.fecha == hoy and b.hora_inicio < ahora:
                continue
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

class ContactoViewSet(viewsets.ModelViewSet):
    queryset = Contacto.objects.all()
    serializer_class = ContactoSerializer
    permission_classes = [permissions.AllowAny]

