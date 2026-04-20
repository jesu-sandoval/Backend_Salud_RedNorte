from django.shortcuts import render

from rest_framework import viewsets, permissions
from .models import Rol, Usuario
from .serializers import RolSerializer, UsuarioSerializer


class RolViewSet(viewsets.ModelViewSet):
    queryset = Rol.objects.all()
    serializer_class = RolSerializer 
    permission_classes = [permissions.IsAdminUser]


class UsuarioViewSet(viewsets.ModelViewSet):
    queryset = Usuario.objects.all()
    serializer_class = UsuarioSerializer 
    permission_classes = [permissions.IsAdminUser]

