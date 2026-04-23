from django.shortcuts import render

# Create your views here.

from rest_framework import viewsets, permissions
from .models import Alergia, FichaMedica, LogAccesoFicha  
from .serializers import AlergiaSerializer, FichaMedicaSerializer, LogAccesoFichaSerializer  

from .permissions import  EsPersonalAutorizado 

class AlergiaViewSet(viewsets.ModelViewSet):
    queryset = Alergia.objects.all()
    serializer_class = AlergiaSerializer 
    permission_classes = [permissions.IsAdminUser]


class FichaViewSet(viewsets.ModelViewSet):
    queryset = FichaMedica.objects.all()
    serializer_class = FichaMedicaSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        LogAccesoFicha.objects.create(
            usuario_id=request.user.id,
            ficha=instance
        )
        
        return super().retrieve(request, *args, **kwargs)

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

   

