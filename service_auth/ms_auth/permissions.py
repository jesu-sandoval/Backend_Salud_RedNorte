from rest_framework import permissions


class EsAdministrador(permissions.BasePermission): 
    #bloquea la entrada a la URL general 
    def has_permission(self, request, view):
        roles_permitidos = ['administrador', 'medico', 'asistencial', 'doctor', 'personal', 'personalclinico']
        user_rol = (request.user.rol.nombre if (request.user.is_authenticated and request.user.rol) else "").lower()
        return request.user.is_authenticated and user_rol in roles_permitidos

    # bloquea la edicion de un usuario que no es admin 
    def has_object_permission(self, request, view, obj): 
        roles_permitidos = ['administrador', 'medico', 'asistencial', 'doctor', 'personal', 'personalclinico']
        user_rol = (request.user.rol.nombre if (request.user.is_authenticated and request.user.rol) else "").lower()
        if user_rol in roles_permitidos:
            return True
        return obj == request.user
    

    