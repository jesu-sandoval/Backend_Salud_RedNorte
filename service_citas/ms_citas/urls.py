from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AlergiaViewSet, FichaViewSet, logAccesoViewSet 
 

#genera la url  
router = DefaultRouter()
#genera la url rolescon los enpoints 
router.register(r'alergia', AlergiaViewSet)
router.register(r'ficha', FichaViewSet)
router.register(r'logacceso', logAccesoViewSet) 

#agregrar la urls recien creadas a las dentro del sistema de rutas 
urlpatterns = [
    path('', include(router.urls)),
]