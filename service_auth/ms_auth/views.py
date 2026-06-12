from django.shortcuts import render

from rest_framework import viewsets, permissions
from .models import Rol, Usuario, Cargo
from .serializers import RolSerializer, UsuarioSerializer, CargoSerializer

from .permissions import  EsAdministrador
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import CustomTokenObtainPairSerializer

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

class RolViewSet(viewsets.ModelViewSet):
    queryset = Rol.objects.all()
    serializer_class = RolSerializer 
    permission_classes = [permissions.IsAdminUser]

class CargoViewSet(viewsets.ModelViewSet):
    queryset = Cargo.objects.all()
    serializer_class = CargoSerializer
    permission_classes = [permissions.AllowAny]


class UsuarioViewSet(viewsets.ModelViewSet):
    queryset = Usuario.objects.all()
    serializer_class = UsuarioSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [permissions.AllowAny()]
            
        if self.action == 'list':
            #solo administrador ve lista
            return [EsAdministrador()]
            
        if self.action == 'retrieve':
            #perfiles publicos para nombres
            return [permissions.AllowAny()]
            
        if self.action in ['update', 'partial_update']:
            #solo administrador edita
            return [EsAdministrador()]
            
        if self.action == 'destroy':
            #solo administrador borra
            return [EsAdministrador()]
            
        return [permissions.IsAuthenticated()]

import random
from datetime import timedelta
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import CodigoRecuperacion

class SolicitarRecuperacionView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        #solicita codigo de recuperacion
        email = request.data.get("email")
        if not email:
            return Response({"error": "El email es requerido"}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            Usuario.objects.get(email=email)
        except Usuario.DoesNotExist:
            return Response({"error": "No existe un usuario registrado con este correo electronico"}, status=status.HTTP_404_NOT_FOUND)
            
        codigo = str(random.randint(100000, 999999))
        CodigoRecuperacion.objects.create(email=email, codigo=codigo)
        return Response({"codigo": codigo}, status=status.HTTP_200_OK)

class VerificarCodigoView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        #verifica codigo de recuperacion
        email = request.data.get("email")
        codigo = request.data.get("codigo")
        if not email or not codigo:
            return Response({"error": "Email y codigo son requeridos"}, status=status.HTTP_400_BAD_REQUEST)
            
        limite = timezone.now() - timedelta(minutes=15)
        registro = CodigoRecuperacion.objects.filter(
            email=email, codigo=codigo, usado=False, creado_en__gte=limite
        ).last()
        
        if not registro:
            return Response({"error": "Codigo invalido o expirado"}, status=status.HTTP_400_BAD_REQUEST)
            
        return Response({"mensaje": "Codigo verificado con exito"}, status=status.HTTP_200_OK)

class RestablecerContrasenaView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        #restablece contrasena de usuario
        email = request.data.get("email")
        codigo = request.data.get("codigo")
        password = request.data.get("password")
        if not email or not codigo or not password:
            return Response({"error": "Email, codigo y password son requeridos"}, status=status.HTTP_400_BAD_REQUEST)
            
        limite = timezone.now() - timedelta(minutes=15)
        registro = CodigoRecuperacion.objects.filter(
            email=email, codigo=codigo, usado=False, creado_en__gte=limite
        ).last()
        
        if not registro:
            return Response({"error": "Codigo invalido o expirado"}, status=status.HTTP_400_BAD_REQUEST)
            
        try:
            usuario = Usuario.objects.get(email=email)
        except Usuario.DoesNotExist:
            return Response({"error": "Usuario no encontrado"}, status=status.HTTP_404_NOT_FOUND)
            
        usuario.set_password(password)
        usuario.save()
        
        registro.usado = True
        registro.save()
        
        return Response({"mensaje": "Contrasena restablecida con exito"}, status=status.HTTP_200_OK)
