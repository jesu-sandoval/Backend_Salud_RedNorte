from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RolViewSet
from ms_auth.views import UsuarioViewSet
 

#genera la url  
router = DefaultRouter()
#genera la url rolescon los enpoints 
router.register(r'rol', RolViewSet)
router.register(r'usuario', UsuarioViewSet)

#agregrar la urls recien creadas a las dentro del sistema de rutas 
urlpatterns = [
    path('', include(router.urls)),
]