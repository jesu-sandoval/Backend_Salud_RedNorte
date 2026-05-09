from django.contrib import admin
from .models import (
    Sucursal, Especialidad, PersonalClinico, PersonalEspecialidad,
    ProcedimientoTipo, Horario, BloqueAtencion, Cita, ListaEspera, OfertaListaEspera, Pago
)

@admin.register(Sucursal)
class SucursalAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'direccion')

@admin.register(Especialidad)
class EspecialidadAdmin(admin.ModelAdmin):
    list_display = ('nombre',)

@admin.register(PersonalClinico)
class PersonalClinicoAdmin(admin.ModelAdmin):
    list_display = ('usuario_id', 'registro_profesional', 'sucursal', 'activo')

@admin.register(Cita)
class CitaAdmin(admin.ModelAdmin):
    list_display = ('id', 'paciente_id', 'sucursal', 'personal', 'fecha_cita', 'hora_cita', 'estado')
    list_filter = ('estado', 'fecha_cita')

@admin.register(ListaEspera)
class ListaEsperaAdmin(admin.ModelAdmin):
    list_display = ('id', 'paciente_id', 'especialidad', 'prioridad', 'estado')
    list_filter = ('estado', 'especialidad')

@admin.register(BloqueAtencion)
class BloqueAtencionAdmin(admin.ModelAdmin):
    list_display = ('personal', 'especialidad', 'fecha', 'hora_inicio', 'hora_fin')
    list_filter = ('fecha', 'especialidad', 'personal')

admin.site.register(PersonalEspecialidad)
admin.site.register(ProcedimientoTipo)
admin.site.register(Horario)
admin.site.register(OfertaListaEspera)
admin.site.register(Pago)