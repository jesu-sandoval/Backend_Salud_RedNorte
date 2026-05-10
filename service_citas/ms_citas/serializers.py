from rest_framework import serializers
from .models import (
    Sucursal, Especialidad, PersonalClinico, PersonalEspecialidad,
    ProcedimientoTipo, Horario, BloqueAtencion, Cita, ListaEspera, OfertaListaEspera, Pago
)

class SucursalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sucursal
        fields = '__all__'

class EspecialidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Especialidad
        fields = '__all__'

class PersonalClinicoSerializer(serializers.ModelSerializer):
    sucursal_nombre = serializers.ReadOnlyField(source='sucursal.nombre')
    especialidades = serializers.SerializerMethodField()
    
    class Meta:
        model = PersonalClinico
        fields = '__all__'

    def get_especialidades(self, obj):
        # Retorna la lista de especialidades asociadas
        return [
            {
                "id": pe.especialidad.id, 
                "nombre": pe.especialidad.nombre,
                "descripcion": pe.especialidad.descripcion
            } 
            for pe in obj.especialidades.all()
        ]

class PersonalEspecialidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = PersonalEspecialidad
        fields = '__all__'

class ProcedimientoTipoSerializer(serializers.ModelSerializer):
    especialidad_nombre = serializers.ReadOnlyField(source='especialidad.nombre')
    
    class Meta:
        model = ProcedimientoTipo
        fields = '__all__'

class HorarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Horario
        fields = '__all__'

class BloqueAtencionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BloqueAtencion
        fields = '__all__'

class CitaSerializer(serializers.ModelSerializer):
    sucursal_nombre = serializers.ReadOnlyField(source='sucursal.nombre')
    procedimiento_nombre = serializers.ReadOnlyField(source='procedimiento_tipo.nombre')
    especialidad_nombre = serializers.ReadOnlyField(source='procedimiento_tipo.especialidad.nombre')
    
    class Meta:
        model = Cita
        fields = '__all__'

class ListaEsperaSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListaEspera
        fields = '__all__'

class OfertaListaEsperaSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfertaListaEspera
        fields = '__all__'

class PagoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pago
        fields = '__all__'