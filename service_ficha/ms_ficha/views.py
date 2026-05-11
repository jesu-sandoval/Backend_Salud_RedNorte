from django.shortcuts import render

# Create your views here.

from rest_framework import viewsets, permissions
from .models import Alergia, FichaMedica, LogAccesoFicha, Medicamento, EnfermedadCie10
from .serializers import (
    AlergiaSerializer, FichaMedicaSerializer, LogAccesoFichaSerializer,
    MedicamentoSerializer, EnfermedadCie10Serializer
)
from rest_framework.response import Response
from .permissions import EsPersonalAutorizado


class MedicamentoViewSet(viewsets.ReadOnlyModelViewSet):
    #lista medicamentos
    queryset = Medicamento.objects.all()
    serializer_class = MedicamentoSerializer
    permission_classes = [permissions.AllowAny]


class EnfermedadCie10ViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = EnfermedadCie10.objects.all()
    serializer_class = EnfermedadCie10Serializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = super().get_queryset()
        cod = self.request.query_params.get('codigo')
        if cod: 
            qs = qs.filter(codigo=cod)
        return qs 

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
        #registra acceso al ver
        instance = self.get_object()
        LogAccesoFicha.objects.create(
            usuario_id=request.user.id,
            ficha=instance
        )
        return super().retrieve(request, *args, **kwargs)
    

    def perform_create(self, serializer):
        #registra acceso al crear
        instance = serializer.save()
        LogAccesoFicha.objects.create(usuario_id=self.request.user.id, ficha=instance, accion='CREAR')

    def perform_update(self, serializer):
        #registra acceso al editar
        instance = serializer.save()
        LogAccesoFicha.objects.create(usuario_id=self.request.user.id, ficha=instance, accion='EDITAR')

    def perform_delete(self, serializer):
        #registra acceso al borrar
        instance = serializer.save()
        LogAccesoFicha.objects.create(usuario_id=self.request.user.id, ficha=instance, accion='ELIMINAR')





    #permite acceso desde bff

class logAccesoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LogAccesoFicha.objects.select_related('ficha').all()
    serializer_class = LogAccesoFichaSerializer  
    permission_classes = []
    authentication_classes = []

   

