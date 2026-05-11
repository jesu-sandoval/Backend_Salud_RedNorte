from django.shortcuts import render

# Create your views here.

from rest_framework import viewsets, permissions
from .models import Alergia, FichaMedica, LogAccesoFicha, Medicamento, EnfermedadCie10
from .serializers import AlergiaSerializer, FichaMedicaSerializer, LogAccesoFichaSerializer
from rest_framework.response import Response
from .permissions import EsPersonalAutorizado


class MedicamentoViewSet(viewsets.ReadOnlyModelViewSet):
    """Lista de medicamentos disponibles (sin autenticación, uso interno del BFF)."""
    queryset = Medicamento.objects.all()
    permission_classes = [permissions.AllowAny]

    def list(self, request, *args, **kwargs):
        return Response([
            {"id": m.id, "nombre": m.nombre, "principio_activo": m.principio_activo, "presentacion": m.presentacion}
            for m in self.queryset
        ])


class EnfermedadCie10ViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = EnfermedadCie10.objects.all()
    permission_classes = []
    authentication_classes = []

    def get_queryset(self):
        qs = EnfermedadCie10.objects.all()
        cod = self.request.query_params.get('codigo')
        if cod: qs = qs.filter(codigo=cod)
        return qs

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        return Response([
            {"id": e.id, "codigo": e.codigo, "descripcion": e.descripcion, "nivel_riesgo": e.nivel_riesgo}
            for e in queryset
        ]) 

class AlergiaViewSet(viewsets.ModelViewSet):
    queryset = Alergia.objects.all()
    serializer_class = AlergiaSerializer 
    permission_classes = []
    authentication_classes = []

class FichaViewSet(viewsets.ModelViewSet):
    queryset = FichaMedica.objects.prefetch_related('alergias', 'enfermedades').all()
    serializer_class = FichaMedicaSerializer
    permission_classes = []
    authentication_classes = []

    def get_queryset(self):
        queryset = self.queryset
        u_id = self.request.query_params.get('usuario_id')
        if u_id:
            queryset = queryset.filter(usuario_id=u_id)
        return queryset

    def retrieve(self, request, *args, **kwargs):
        #cuando ve 
        instance = self.get_object()
        LogAccesoFicha.objects.create(
            usuario_id=request.user.id,
            ficha=instance
        )
        return super().retrieve(request, *args, **kwargs)
    

    def perform_create(self, serializer):
        #cuando se guarda 
        instance = serializer.save()
        LogAccesoFicha.objects.create(usuario_id=self.request.user.id, ficha=instance, accion='CREAR')

    def perform_update(self, serializer):
        #cuando se edita
        instance = serializer.save()
        LogAccesoFicha.objects.create(usuario_id=self.request.user.id, ficha=instance, accion='EDITAR')

    def perform_delete(self, serializer):
        #cuando se edita
        instance = serializer.save()
        LogAccesoFicha.objects.create(usuario_id=self.request.user.id, ficha=instance, accion='ELIMINAR')





    # Eliminado get_permissions para permitir acceso abierto desde BFF

class logAccesoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LogAccesoFicha.objects.select_related('ficha').all()
    serializer_class = LogAccesoFichaSerializer  
    permission_classes = []
    authentication_classes = []

   

