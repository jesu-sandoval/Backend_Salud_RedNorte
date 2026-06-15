from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RolViewSet, CargoViewSet
from ms_auth.views import UsuarioViewSet
 

#genera la url  
router = DefaultRouter()
#genera la url rolescon los enpoints 
router.register(r'rol', RolViewSet)
router.register(r'usuario', UsuarioViewSet)
router.register(r'cargo', CargoViewSet)

from rest_framework_simplejwt.views import TokenRefreshView
from .views import CustomTokenObtainPairView, SolicitarRecuperacionView, VerificarCodigoView, RestablecerContrasenaView

#agregrar la urls recien creadas a las dentro del sistema de rutas 
urlpatterns = [
    path('login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('solicitar-recuperacion/', SolicitarRecuperacionView.as_view(), name='solicitar-recuperacion'),
    path('verificar-codigo/', VerificarCodigoView.as_view(), name='verificar-codigo'),
    path('restablecer-contrasena/', RestablecerContrasenaView.as_view(), name='restablecer-contrasena'),
    path('', include(router.urls)),
]