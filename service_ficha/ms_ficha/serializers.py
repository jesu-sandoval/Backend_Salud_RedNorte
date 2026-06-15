from rest_framework import serializers
from .models import FichaMedica, Alergia, EnfermedadCie10 , LogAccesoFicha, Medicamento
import requests

class AlergiaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alergia
        fields = ['id', 'nombre', 'tipo', 'descripcion']

class MedicamentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Medicamento
        fields = ['id', 'codigo', 'nombre', 'principio_activo', 'presentacion']

class EnfermedadCie10Serializer(serializers.ModelSerializer):
    class Meta:
        model = EnfermedadCie10
        fields = ['id', 'codigo', 'descripcion', 'nivel_riesgo', 'peso_riesgo']

class FichaMedicaSerializer(serializers.ModelSerializer): 
    paciente_detalle = serializers.SerializerMethodField()
    alergias = AlergiaSerializer(many=True, read_only=True) 
    alergias_ids = serializers.PrimaryKeyRelatedField(many=True, queryset=Alergia.objects.all(), source='alergias', write_only=True, required=False)
    
    #permite codigos nuevos
    enfermedades = serializers.SlugRelatedField(
        many=True, 
        queryset=EnfermedadCie10.objects.all(), 
        slug_field='codigo', 
        required=False
    )
    enfermedades_detalle = EnfermedadCie10Serializer(many=True, source='enfermedades', read_only=True)

    class Meta:
        model = FichaMedica 
        fields = ['id', 'usuario_id','paciente_detalle', 'grupo_sanguineo', 'peso', 'altura', 'antecedentes_familiares', 'antecedentes_personales', 'alergias', 'alergias_ids', 'enfermedades', 'enfermedades_detalle', 'imc']

    def to_internal_value(self, data):
        #crea enfermedad si no existe
        if 'enfermedades' in data and isinstance(data['enfermedades'], list):
            for codigo in data['enfermedades']:
                EnfermedadCie10.objects.get_or_create(
                    codigo=codigo,
                    defaults={'descripcion': f'Enfermedad registrada: {codigo}', 'nivel_riesgo': 'PENDIENTE', 'peso_riesgo': 0}
                )
        return super().to_internal_value(data)

    def get_paciente_detalle(self, obj):
        import os
        auth_service_url = os.getenv("AUTH_SERVICE_URL")
        if not auth_service_url:
            return {"error": "Auth URL no configurada"}
        url = f"{auth_service_url}usuario/{obj.usuario_id}/"
        try:
            response = requests.get(url, timeout=2)  
            if response.status_code == 200:
                data = response.json() 
                return {
                    "nombre": data.get("first_name"),
                    "apellido": data.get("last_name"),
                    "rut": data.get("username")  
                }
        except Exception:
            return {"error": "Auth offline"}
        return None


class LogAccesoFichaSerializer(serializers.ModelSerializer):
    class Meta:
        model = LogAccesoFicha
        fields = '__all__'