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