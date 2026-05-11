from rest_framework import permissions

class EsPersonalAutorizado(permissions.BasePermission):
    #solo medicos o admin via jwt
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        #lee rol del jwt
        if request.auth and isinstance(request.auth, dict):
            rol_usuario = request.auth.get('rol', '').lower()
            return rol_usuario in ['médico', 'medico', 'administrador', 'admin']
            
        return False
