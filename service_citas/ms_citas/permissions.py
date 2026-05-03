from rest_framework import permissions


class EsPersonalAutorizado(permissions.BasePermission): 
    def has_permission(self, request, view):
        #verificamos si es un usuario valido y tiene rol en el JWT
        roles_permitidos = ['administrador', 'personalclinico']
        
        # request.auth contiene el payload del JWT si está autenticado con JWT
        if request.auth and isinstance(request.auth, dict) or hasattr(request.auth, 'get'):
            user_rol = request.auth.get('rol')
            return request.user.is_authenticated and user_rol in roles_permitidos
            
        #fallback por si usan sesiones en vez de JWT
        return (
            request.user.is_authenticated and 
            hasattr(request.user, 'rol') and request.user.rol and 
            request.user.rol.nombre in roles_permitidos
        )

    def has_object_permission(self, request, view, obj): 
        roles_permitidos = ['administrador', 'personalclinico']
        
        #leer el rol desde el JWT si existe
        if request.auth and hasattr(request.auth, 'get'):
            user_rol = request.auth.get('rol')
        else:
            #fallback a la base de datos
            user_rol = request.user.rol.nombre if (hasattr(request.user, 'rol') and request.user.rol) else None
            
        if user_rol in roles_permitidos:
            return True
            
        #el paciente SOLO puede ver su propia ficha
        return obj.usuario_id == request.user.id
