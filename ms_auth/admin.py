from django.contrib import admin

# Register your models here.
from .models import Usuario 
from django.contrib.auth.admin import UserAdmin
from .models import Usuario, Rol 


admin.site.register(Rol)


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin): 
    fieldsets = UserAdmin.fieldsets + (
        ('Información de Salud', {'fields': ('rut', 'telefono', 'fecha_nacimiento', 'rol')}),
    ) 
    list_display = ['username', 'email', 'rut', 'rol', 'is_staff']

 
