from rest_framework import serializers
from .models import FichaMedica, Alergia, EnfermedadCie10 , LogAccesoFicha
import requests

class AlergiaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alergia
        fields = ['nombre', 'tipo']

class FichaMedicaSerializer(serializers.ModelSerializer): 
    paciente_detalle = serializers.SerializerMethodField()
    alergias = AlergiaSerializer(many=True, read_only=True) 
    enfermedades = serializers.SlugRelatedField(many=True,  read_only=True, slug_field='codigo')

    class Meta:
        model = FichaMedica 
        fields = ['id', 'usuario_id','paciente_detalle', 'grupo_sanguineo', 'peso', 'altura', 'antecedentes_familiares','alergias', 'enfermedades' ,'imc']
    def get_paciente_detalle(self, obj):
        #llamada interna al microservicio de AUTH
        url = f"http://127.0.0.1:8000/api/auth/usuarios/{obj.usuario_id}/"
        try:
            response = requests.get(url, timeout=2)  
            if response.status_code == 200:
                data = response.json() 
                return {
                    "nombre": data.get("first_name"),
                    "apellido": data.get("last_name"),
                    "rut": data.get("username")  
                }
        except requests.exceptions.RequestException:
            return {"error": "Servicio de autenticación no disponible"}
        return None


class LogAccesoFichaSerializer(serializers.ModelSerializer):
    class Meta:
        model = LogAccesoFicha
        fields = '__all__'