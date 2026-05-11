from rest_framework import permissions


class EsPersonalAutorizado(permissions.BasePermission): 
    def has_permission(self, request, view):
        #valida rol en jwt
        roles_permitidos = ['medico', 'doctor', 'asistencial', 'personal', 'admin', 'administrador', 'personalclinico']
        
        if request.auth and (isinstance(request.auth, dict) or hasattr(request.auth, 'get')):
            user_rol = (request.auth.get('rol') or "").lower()
            if user_rol in roles_permitidos:
                return True
                
        #busca usuario autenticado
        return request.user and request.user.is_authenticated and hasattr(request.user, 'rol') and request.user.rol.nombre.lower() in roles_permitidos
            
        #busca sesion activa
        return (
            request.user.is_authenticated and 
            hasattr(request.user, 'rol') and request.user.rol and 
            request.user.rol.nombre in roles_permitidos
        )

    def has_object_permission(self, request, view, obj): 
        roles_permitidos = ['medico', 'doctor', 'asistencial', 'personal', 'admin', 'administrador', 'personalclinico']
        
        #lee rol del jwt
        if request.auth and hasattr(request.auth, 'get'):
            user_rol = (request.auth.get('rol') or "").lower()
        else:
            #busca rol en base de datos
            user_rol = (request.user.rol.nombre if (hasattr(request.user, 'rol') and request.user.rol) else "").lower()
            
        if user_rol in roles_permitidos:
            return True
            
        #paciente ve su propia ficha
        return obj.usuario_id == request.user.id
