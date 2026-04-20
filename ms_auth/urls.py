from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RolViewSet
from ms_auth.views import UsuarioViewSet
 
router = DefaultRouter()
router.register(r'roles', RolViewSet)
router.register(r'usuario', UsuarioViewSet)

urlpatterns = [
    path('', include(router.urls)),
]