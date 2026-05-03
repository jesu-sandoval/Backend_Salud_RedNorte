from rest_framework import permissions

class EsPersonalAutorizado(permissions.BasePermission):
    """
    Permite acceso solo a usuarios con roles 'médico' o 'administrador'.
    Lee el rol directamente desde el token JWT sin consultar a base de datos.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        #el jwt de simplejwt inyecta el payload en request.auth
        if request.auth and isinstance(request.auth, dict):
            rol_usuario = request.auth.get('rol', '').lower()
            return rol_usuario in ['médico', 'medico', 'administrador', 'admin']
            
        return False
