from rest_framework import serializers
from .models import FichaMedica, Alergia, EnfermedadCie10 , LogAccesoFicha


class AlergiaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alergia
        fields = ['nombre', 'tipo']

class FichaMedicaSerializer(serializers.ModelSerializer): 
    alergias = AlergiaSerializer(many=True, read_only=True) 
    enfermedades = serializers.SlugRelatedField(many=True,  read_only=True, slug_field='codigo')

    class Meta:
        model = FichaMedica 
        fields = ['id', 'usuario_id', 'grupo_sanguineo', 'peso', 'altura', 'antecedentes_familiares','alergias', 'enfermedades' ,'imc']


class LogAccesoFichaSerializer(serializers.ModelSerializer):
    class Meta:
        model = LogAccesoFicha
        fields = '__all__'