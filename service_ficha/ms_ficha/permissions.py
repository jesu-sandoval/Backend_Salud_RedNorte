from rest_framework import permissions


class EsPersonalAutorizado(permissions.BasePermission): 
    def has_permission(self, request, view):
        # En microservicios, confiamos en el rol firmado en el JWT
        roles_permitidos = ['medico', 'doctor', 'asistencial', 'personal', 'admin', 'administrador', 'personalclinico']
        
        if request.auth and (isinstance(request.auth, dict) or hasattr(request.auth, 'get')):
            user_rol = (request.auth.get('rol') or "").lower()
            if user_rol in roles_permitidos:
                return True
                
        # Si no hay token o rol, permitimos si el usuario está autenticado localmente (fallback)
        return request.user and request.user.is_authenticated and hasattr(request.user, 'rol') and request.user.rol.nombre.lower() in roles_permitidos
            
        #fallback por si usan sesiones en vez de JWT
        return (
            request.user.is_authenticated and 
            hasattr(request.user, 'rol') and request.user.rol and 
            request.user.rol.nombre in roles_permitidos
        )

    def has_object_permission(self, request, view, obj): 
        roles_permitidos = ['medico', 'doctor', 'asistencial', 'personal', 'admin', 'administrador', 'personalclinico']
        
        #leer el rol desde el JWT si existe
        if request.auth and hasattr(request.auth, 'get'):
            user_rol = (request.auth.get('rol') or "").lower()
        else:
            #fallback a la base de datos
            user_rol = (request.user.rol.nombre if (hasattr(request.user, 'rol') and request.user.rol) else "").lower()
            
        if user_rol in roles_permitidos:
            return True
            
        #el paciente SOLO puede ver su propia ficha
        return obj.usuario_id == request.user.id
