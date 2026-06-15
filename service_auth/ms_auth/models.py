from django.db import models
from django.contrib.auth.models import AbstractUser



class Rol(models.Model):
    nombre = models.CharField(max_length=50)

    def __str__(self):
        return self.nombre

class Cargo(models.Model):
    nombre = models.CharField(max_length=100)

    def __str__(self):
        return self.nombre

class Usuario(AbstractUser):
    email = models.EmailField(unique=True)
    rut = models.CharField(max_length=20, unique=True, db_index=True)
    dv = models.CharField(max_length=1, null=True, blank=True)
    telefono = models.CharField(max_length=20, null=True, blank=True)
    fecha_nacimiento = models.DateField(null=True, blank=True)
    rol = models.ForeignKey(Rol, on_delete=models.PROTECT, null=True, blank=True, db_index=True)
    cargo = models.ForeignKey(Cargo, on_delete=models.SET_NULL, null=True, blank=True, db_index=True)
    sexo = models.CharField(max_length=20, null=True, blank=True)
    foto = models.TextField(null=True, blank=True)
    firma = models.TextField(null=True, blank=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'rut']

class CodigoRecuperacion(models.Model):
    email = models.EmailField(db_index=True)
    codigo = models.CharField(max_length=6)
    creado_en = models.DateTimeField(auto_now_add=True)
    usado = models.BooleanField(default=False)

    def __str__(self):
        return f"Codigo para {self.email}: {self.codigo}"
 
 