from django.db import models

class FichaMedica(models.Model):
    GRUPO_SANGUINEOS = [
        ('O+', 'O Positivo'),
        ('O-', 'O Negativo'),
        ('A+', 'A Positivo'),
        ('A-', 'A Negativo'),
        ('B+', 'B Positivo'),
        ('B-', 'B Negativo'),
        ('AB+', 'AB Positivo'),
        ('AB-', 'AB Negativo'),
    ]

    usuario_id = models.IntegerField(unique=True)
    grupo_sanguineo = models.CharField(max_length=3, choices=GRUPO_SANGUINEOS, default='O+')
    peso = models.FloatField(help_text='Peso en kilos', null=True, blank=True)
    altura = models.FloatField(help_text='Altura en centímetros', null=True, blank=True)
    antecedentes_familiares = models.TextField(null=True, blank=True)
    antecedentes_personales = models.TextField(null=True, blank=True)
    
    alergias = models.ManyToManyField('Alergia', blank=True, related_name='fichas_asociadas')
    enfermedades = models.ManyToManyField('EnfermedadCie10', blank=True, related_name='fichas_asociadas')

    def __str__(self):
        return f"Ficha Usuario: {self.usuario_id}"

    @property
    def imc(self) -> float: 
        if self.peso and self.altura:
            altura_m = self.altura / 100
            return round(self.peso / (altura_m ** 2), 2)
        return 0.0


class Alergia(models.Model):
    TIPO_ALERGIAS = [
        ('ALIMENTARIA', 'Alimentaria'),
        ('MEDICAMENTOSA', 'Medicamentosa'),
        ('AMBIENTAL', 'Ambiental'),]
    nombre = models.CharField(max_length=100, default="Alergia no especificada")
    tipo = models.CharField(max_length=20, choices=TIPO_ALERGIAS, null=True, blank=True) 
    descripcion = models.TextField(null=True, blank=True)

    def __str__(self): 
        return f"{self.nombre} ({self.tipo})"
 
 
 


class EnfermedadCie10(models.Model):
    codigo = models.CharField(max_length=10, unique=True)
    descripcion = models.TextField()
    nivel_riesgo = models.CharField(max_length=20) 
    peso_riesgo = models.IntegerField(default=0, help_text="Peso numerico para calcular prioridad en listas de espera")

    def __str__(self): 
        return f"{self.codigo} - {self.descripcion}"

class Medicamento(models.Model):
    codigo = models.CharField(max_length=50, unique=True, help_text="Código identificador del medicamento")
    nombre = models.CharField(max_length=200, help_text="Nombre comercial o genérico")
    principio_activo = models.CharField(max_length=200, null=True, blank=True)
    presentacion = models.CharField(max_length=100, null=True, blank=True, help_text="Ej: Comprimidos 500mg")

    def __str__(self):
        return f"{self.nombre} ({self.presentacion})"

class LogAccesoFicha(models.Model):
    ACCIONES = [
        ('VER', 'Visualización'),
        ('CREAR', 'Creación'),
        ('EDITAR', 'Modificación'),
        ('ELIMINAR', 'Eliminación'),
    ]
    usuario_id = models.IntegerField(db_index=True)
    accion = models.CharField(max_length=10, choices=ACCIONES, default='VER') 
    ficha = models.ForeignKey(FichaMedica, on_delete=models.CASCADE)
    fecha_hora_acceso = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"{self.accion} - Usuario {self.usuario_id} a Ficha {self.ficha.id}"