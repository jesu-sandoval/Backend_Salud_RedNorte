from rest_framework import serializers
from .models import Usuario, Rol


class RolSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rol
        fields = '__all__'

class UsuarioSerializer(serializers.ModelSerializer):
    rol_nombre=serializers.ReadOnlyField(source='rol.nombre')
    class Meta:
        model = Usuario
        fields = ["id","username", 'email', 'rut', 'telefono', 'rol', 'rol_nombre', 'is_staff']

from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['rut'] = user.rut
        if user.rol:
            token['rol'] = user.rol.nombre
        else:
            token['rol'] = None
        
        return token