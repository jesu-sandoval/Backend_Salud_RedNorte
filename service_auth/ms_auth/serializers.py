from rest_framework import serializers
from .models import Usuario, Rol
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

class RolSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rol
        fields = '__all__'

class UsuarioSerializer(serializers.ModelSerializer):
    rol_nombre = serializers.SerializerMethodField()
    password = serializers.CharField(write_only=True)

    def get_rol_nombre(self, obj):
        return obj.rol.nombre if obj.rol else None

    rol = serializers.PrimaryKeyRelatedField(queryset=Rol.objects.all(), required=False, allow_null=True)

    class Meta:
        model = Usuario
        fields = ["id", "username", "password", "first_name", "last_name", "email", "rut", "telefono", "fecha_nacimiento", "rol", "rol_nombre", "is_staff"]

    def validate_rut(self, value):
        return value.strip()

    def create(self, validated_data):
        # Usamos create_user para que Django maneje correctamente el hashing y el USERNAME_FIELD
        return Usuario.objects.create_user(**validated_data)

 



class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['rut'] = user.rut
        token['name'] = f"{user.first_name} {user.last_name}"
        if user.rol:
            token['rol'] = user.rol.nombre
        else:
            token['rol'] = None
        
        return token