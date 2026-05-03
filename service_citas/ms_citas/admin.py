from django.contrib import admin
from .models import FichaMedica, Alergia, EnfermedadCie10, LogAccesoFicha
from .models import FichaMedica

# Register your models here.
@admin.register(FichaMedica)
class FichaMedicaAdmin(admin.ModelAdmin):  
    filter_horizontal = ('enfermedades', 'alergias')
    search_fields = ('usuario_id',)



@admin.register(Alergia)
class AlergiaAdmin(admin.ModelAdmin): 
    list_display = ('tipo', 'descripcion') 
    list_filter = ('tipo',)

@admin.register(EnfermedadCie10)
class EnfermedadAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'descripcion', 'nivel_riesgo') 
    search_fields = ('codigo', 'descripcion')

@admin.register(LogAccesoFicha)
class LogAdmin(admin.ModelAdmin):
    list_display = ('usuario_id', 'ficha', 'fecha_hora_acceso') 
    readonly_fields = ('usuario_id', 'ficha', 'fecha_hora_acceso')