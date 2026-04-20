from django.db import models
from django.contrib.auth.models import AbstractUser



class Rol(models.Model):
    nombre = models.CharField(max_length=50)

    def __str__(self):
        return self.nombre

class Usuario(AbstractUser):
    rut = models.CharField(max_length=12, unique=True)
    dv = models.CharField(max_length=1)
    telefono = models.CharField(max_length=20,null=True, blank=True) 
    fecha_nacimiento = models.DateField(null=True, blank=True)
    rol = models.ForeignKey(Rol, on_delete=models.PROTECT, null=True, blank=True)
 
 