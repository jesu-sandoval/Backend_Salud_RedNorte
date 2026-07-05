from rest_framework import serializers
from .models import Usuario, Rol, Cargo
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

class RolSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rol
        fields = '__all__'

class CargoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cargo
        fields = '__all__'

class UsuarioSerializer(serializers.ModelSerializer):
    rol_nombre = serializers.SerializerMethodField()
    cargo_nombre = serializers.SerializerMethodField()
    password = serializers.CharField(write_only=True, required=False)

    def get_rol_nombre(self, obj):
        return obj.rol.nombre if obj.rol else None

    def get_cargo_nombre(self, obj):
        return obj.cargo.nombre if obj.cargo else None

    rol = serializers.PrimaryKeyRelatedField(queryset=Rol.objects.all(), required=False, allow_null=True)
    cargo = serializers.PrimaryKeyRelatedField(queryset=Cargo.objects.all(), required=False, allow_null=True)

    class Meta:
        model = Usuario
        fields = ["id", "username", "password", "first_name", "last_name", "email", "rut", "dv", "telefono", "fecha_nacimiento", "rol", "rol_nombre", "cargo", "cargo_nombre", "is_staff", "sexo", "foto", "firma"]

    def validate_rut(self, value):
        return value.strip()

    def create(self, validated_data):
        #crea usuario
        if 'rol' not in validated_data or validated_data['rol'] is None:
            try:
                paciente_rol = Rol.objects.get(nombre__iexact='Paciente')
                validated_data['rol'] = paciente_rol
            except Rol.DoesNotExist:
                pass
        return Usuario.objects.create_user(**validated_data)

    def update(self, instance, validated_data):
        #actualiza usuario con hash
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance

 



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