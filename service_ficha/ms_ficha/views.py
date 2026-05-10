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
    """Lista de enfermedades CIE-10 disponibles (sin autenticación, uso interno del BFF)."""
    queryset = EnfermedadCie10.objects.all()
    permission_classes = [permissions.AllowAny]

    def list(self, request, *args, **kwargs):
        return Response([
            {"id": e.id, "codigo": e.codigo, "descripcion": e.descripcion, "nivel_riesgo": e.nivel_riesgo}
            for e in self.queryset
        ]) 

class AlergiaViewSet(viewsets.ModelViewSet):
    queryset = Alergia.objects.all()
    serializer_class = AlergiaSerializer 
    permission_classes = [permissions.AllowAny]


class FichaViewSet(viewsets.ModelViewSet):
    queryset = FichaMedica.objects.all()
    serializer_class = FichaMedicaSerializer

    def get_queryset(self):
        queryset = FichaMedica.objects.all()
        usuario_id = self.request.query_params.get('usuario_id')
        if usuario_id:
            queryset = queryset.filter(usuario_id=usuario_id)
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





    def get_permissions(self):
        if self.action == 'list':
            # Solo personal autorizado puede ver la lista global
            return [EsPersonalAutorizado()]
            
        if self.action in ['retrieve', 'update', 'partial_update']:
            # El personal o el dueño pueden acceder a la ficha específica
            return [(EsPersonalAutorizado | permissions.IsAuthenticated)()]
            # Nota: has_object_permission hará el resto del trabajo
            
        if self.action == 'destroy':
            # Solo el administrador real (puedes ser más estricto aquí)
            return [permissions.IsAdminUser()]
            
        return [permissions.IsAuthenticated()]
    
class logAccesoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LogAccesoFicha.objects.all()
    serializer_class = LogAccesoFichaSerializer  
    permission_classes = [EsPersonalAutorizado]

   

