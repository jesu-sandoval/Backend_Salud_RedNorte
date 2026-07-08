from django.db import models

class Sucursal(models.Model):
    nombre = models.CharField(max_length=100)
    direccion = models.TextField()
    lng = models.FloatField(help_text="Longitud Mapbox")
    lat = models.FloatField(help_text="Latitud Mapbox")

    def __str__(self):
        return self.nombre

class Especialidad(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True, null=True, help_text="Descripcion detallada de la especialidad")
    img = models.URLField(blank=True, null=True, help_text="URL de la imagen representativa")

    def __str__(self):
        return self.nombre

class PersonalClinico(models.Model):
    usuario_id = models.IntegerField(db_index=True, help_text="ID del usuario en service_auth")
    sucursal = models.ForeignKey(Sucursal, on_delete=models.CASCADE, related_name='personal')
    registro_profesional = models.CharField(max_length=50)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"Médico (User ID: {self.usuario_id}) - {self.registro_profesional}"


class PersonalEspecialidad(models.Model):
    personal = models.ForeignKey(PersonalClinico, on_delete=models.CASCADE, related_name='especialidades')
    especialidad = models.ForeignKey(Especialidad, on_delete=models.CASCADE)


class ProcedimientoTipo(models.Model):
    nombre = models.CharField(max_length=100)
    especialidad = models.ForeignKey(Especialidad, on_delete=models.CASCADE, related_name='procedimientos')
    precio_base = models.IntegerField()
    nivel_urgencia = models.IntegerField(default=1, help_text="1: Control, 5: Cirugía Urgente")

    def __str__(self):
        return f"{self.nombre} (${self.precio_base})"


class Horario(models.Model):
    personal = models.ForeignKey(PersonalClinico, on_delete=models.CASCADE, related_name='horarios')
    sucursal = models.ForeignKey(Sucursal, on_delete=models.CASCADE)
    dia_semana = models.IntegerField(help_text="0: Lunes, 6: Domingo")
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()

class BloqueAtencion(models.Model):
    personal = models.ForeignKey(PersonalClinico, on_delete=models.CASCADE, related_name='bloques_atencion')
    sucursal = models.ForeignKey(Sucursal, on_delete=models.CASCADE)
    especialidad = models.ForeignKey(Especialidad, on_delete=models.CASCADE)
    fecha = models.DateField(db_index=True, help_text="Fecha específica de apertura de agenda")
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    
    def clean(self):
        from django.core.exceptions import ValidationError
        if self.personal_id and self.especialidad_id:
            #valida especialidad
            tiene_especialidad = self.personal.especialidades.filter(especialidad=self.especialidad).exists()
            if not tiene_especialidad:
                raise ValidationError({"especialidad": "La especialidad seleccionada no esta asociada a este medico."})

    def __str__(self):
        return f"{self.personal} - {self.especialidad.nombre} - {self.fecha} ({self.hora_inicio} a {self.hora_fin})"



class Cita(models.Model):
    ESTADOS = [
        ('reservada', 'Reservada'),
        ('completada', 'Completada'),
        ('cancelada', 'Cancelada'),
        ('bloqueada_espera', 'Bloqueada por lista de espera'),
        ('pendiente_confirmacion', 'Pendiente de Confirmación'),]
    sucursal = models.ForeignKey(Sucursal, on_delete=models.CASCADE)
    personal = models.ForeignKey(PersonalClinico, on_delete=models.CASCADE)
    paciente_id = models.IntegerField(db_index=True, help_text="ID del paciente en service_auth")
    procedimiento_tipo = models.ForeignKey(ProcedimientoTipo, on_delete=models.CASCADE)
    fecha_cita = models.DateField(db_index=True)
    hora_cita = models.TimeField()
    email_contacto = models.EmailField(null=True, blank=True, help_text="Correo para notificaciones de esta cita")
    telefono_contacto = models.CharField(max_length=20, null=True, blank=True, help_text="Teléfono para notificaciones de esta cita")
    nombre_contacto = models.CharField(max_length=255, null=True, blank=True, help_text="Nombre del paciente para esta cita")
    rut_contacto = models.CharField(max_length=20, null=True, blank=True, help_text="RUT del paciente para esta cita")
    estado = models.CharField(max_length=25, choices=ESTADOS, default='reservada', db_index=True)
    observaciones_medicas = models.TextField(null=True, blank=True, help_text="Descripción del procedimiento")
    receta_digital = models.JSONField(null=True, blank=True, help_text="Lista de medicamentos recetados e indicaciones")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['personal', 'fecha_cita', 'hora_cita'],
                name='unique_cita_bloque',
                condition=~models.Q(estado='cancelada')
            )
        ]
    
    def __str__(self):
        return f"Cita {self.id} - Paciente ID: {self.paciente_id} - Estado: {self.estado}"

    @property
    def es_editable(self):
        #valida edicion
        if self.estado in ['completada', 'cancelada']:
            return False
        return True

class ListaEspera(models.Model):
    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('completada', 'Completada'),
        ('expirada', 'Expirada'),
    ]
    paciente_id = models.IntegerField(db_index=True)
    especialidad = models.ForeignKey(Especialidad, on_delete=models.CASCADE)
    sucursal = models.ForeignKey(Sucursal, on_delete=models.SET_NULL, null=True, blank=True)
    procedimiento_tipo = models.ForeignKey(ProcedimientoTipo, on_delete=models.SET_NULL, null=True, blank=True)
    medico_preferido = models.ForeignKey(PersonalClinico, on_delete=models.SET_NULL, null=True, blank=True)
    hora_inicio_pref = models.TimeField()
    hora_fin_pref = models.TimeField()
    dias_preferidos = models.CharField(max_length=50, help_text="Ej: LUN,MAR,VIE")
    prioridad = models.IntegerField(default=1)
    intentos_oferta = models.IntegerField(default=0, help_text="Suma 1 por cada oferta. Si llega a 2 expira.")
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    activo = models.BooleanField(default=True)

class OfertaListaEspera(models.Model):
    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('aceptada', 'Aceptada'),
        ('rechazada', 'Rechazada'),
        ('expirada', 'Expirada'),]
    lista_espera = models.ForeignKey(ListaEspera, on_delete=models.CASCADE, related_name='ofertas')
    cita_propuesta = models.ForeignKey(Cita, on_delete=models.CASCADE)
    fecha_oferta = models.DateTimeField(auto_now_add=True)
    fecha_expiracion = models.DateTimeField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')




class Pago(models.Model):
    ESTADOS = [('pendiente', 'Pendiente'),
        ('completado', 'Completado'),
        ('fallido', 'Fallido'),]
    cita = models.OneToOneField(Cita, on_delete=models.CASCADE, related_name='pago')
    paciente_id = models.IntegerField()
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    metodo_pago = models.CharField(max_length=50)
    fecha_pago = models.DateTimeField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')

class Contacto(models.Model):
    nombre = models.CharField(max_length=100)
    email = models.EmailField()
    telefono = models.CharField(max_length=20, null=True, blank=True)
    asunto = models.CharField(max_length=255, null=True, blank=True)
    mensaje = models.TextField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=20, default='pendiente')
    respuesta = models.TextField(null=True, blank=True)

    def __str__(self):
        return f"Contacto {self.id} - {self.nombre} - {self.estado}"
