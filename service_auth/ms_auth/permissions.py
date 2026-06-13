from rest_framework import permissions


class EsAdministrador(permissions.BasePermission): 
    #bloquea acceso general
    def has_permission(self, request, view):
        if request.user.is_superuser:
            return True
        roles_permitidos = ['administrador', 'admin', 'medico', 'asistencial', 'doctor', 'personal', 'personalclinico']
        user_rol = (request.user.rol.nombre if (request.user.is_authenticated and request.user.rol) else "").lower()
        return request.user.is_authenticated and user_rol in roles_permitidos

    #bloquea edicion si no es admin
    def has_object_permission(self, request, view, obj): 
        if request.user.is_superuser:
            return True
        roles_permitidos = ['administrador', 'admin', 'medico', 'asistencial', 'doctor', 'personal', 'personalclinico']
        user_rol = (request.user.rol.nombre if (request.user.is_authenticated and request.user.rol) else "").lower()
        if user_rol in roles_permitidos:
            return True
        return obj == request.user
    