from rest_framework import serializers
from .models import (
    Sucursal, Especialidad, PersonalClinico, PersonalEspecialidad,
    ProcedimientoTipo, Horario, BloqueAtencion, Cita, ListaEspera, OfertaListaEspera, Pago, Contacto
)

class ContactoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contacto
        fields = '__all__'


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

    def validate(self, data):
        #valida fecha y hora de la cita al crear
        if not self.instance:
            from django.utils import timezone
            hoy = timezone.localdate()
            ahora = timezone.localtime().time()
            
            fecha_cita = data.get('fecha_cita')
            hora_cita = data.get('hora_cita')
            
            if fecha_cita:
                if fecha_cita < hoy:
                    raise serializers.ValidationError({"fecha_cita": "No se puede reservar una cita en una fecha pasada."})
                if fecha_cita == hoy and hora_cita and hora_cita < ahora:
                    raise serializers.ValidationError({"hora_cita": "No se puede reservar una cita en un horario que ya paso."})
        return data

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