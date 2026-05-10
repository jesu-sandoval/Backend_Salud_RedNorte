from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AlergiaViewSet, FichaViewSet, logAccesoViewSet, MedicamentoViewSet, EnfermedadCie10ViewSet

router = DefaultRouter()
router.register(r'alergia', AlergiaViewSet)
router.register(r'ficha', FichaViewSet)
router.register(r'logacceso', logAccesoViewSet)
router.register(r'medicamentos', MedicamentoViewSet)
router.register(r'enfermedades', EnfermedadCie10ViewSet)

urlpatterns = [
    path('', include(router.urls)),
]