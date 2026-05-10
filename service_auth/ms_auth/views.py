from django.shortcuts import render

from rest_framework import viewsets, permissions
from .models import Rol, Usuario
from .serializers import RolSerializer, UsuarioSerializer

from .permissions import  EsAdministrador
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import CustomTokenObtainPairSerializer

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

class RolViewSet(viewsets.ModelViewSet):
    queryset = Rol.objects.all()
    serializer_class = RolSerializer 
    permission_classes = [permissions.IsAdminUser]


class UsuarioViewSet(viewsets.ModelViewSet):
    queryset = Usuario.objects.all()
    serializer_class = UsuarioSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [permissions.AllowAny()]
            
        if self.action == 'list':
            # Solo el administrador puede ver la lista de todos
            return [EsAdministrador()]
            
        if self.action == 'retrieve':
            # Permitir ver perfiles individuales de forma pública (para nombres de doctores)
            return [permissions.AllowAny()]
            
        if self.action in ['update', 'partial_update']:
            # Solo el administrador puede editar
            return [EsAdministrador()]
            
        if self.action == 'destroy':
            # Solo el administrador puede borrar
            return [EsAdministrador()]
            
        return [permissions.IsAuthenticated()]
