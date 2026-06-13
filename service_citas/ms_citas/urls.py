from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    SucursalViewSet, EspecialidadViewSet, PersonalClinicoViewSet,
    PersonalEspecialidadViewSet, ProcedimientoTipoViewSet, HorarioViewSet,
    CitaViewSet, ListaEsperaViewSet, OfertaListaEsperaViewSet, PagoViewSet, ContactoViewSet, BloqueAtencionViewSet
)

router = DefaultRouter()
router.register(r'sucursales', SucursalViewSet)
router.register(r'especialidades', EspecialidadViewSet)
router.register(r'personal-clinico', PersonalClinicoViewSet)
router.register(r'personal-especialidades', PersonalEspecialidadViewSet)
router.register(r'procedimientos-tipo', ProcedimientoTipoViewSet)
router.register(r'horarios', HorarioViewSet)
router.register(r'citas', CitaViewSet)
router.register(r'lista-espera', ListaEsperaViewSet)
router.register(r'ofertas-espera', OfertaListaEsperaViewSet)
router.register(r'pagos', PagoViewSet)
router.register(r'contactos', ContactoViewSet)
router.register(r'bloques-atencion', BloqueAtencionViewSet)

urlpatterns = [
    path('', include(router.urls)),
]