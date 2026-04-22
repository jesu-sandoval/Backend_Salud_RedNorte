from rest_framework import permissions


class EsAdministrador(permissions.BasePermission): 
    #bloquea la entrada a la URL general 
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and 
            request.user.rol and 
            request.user.rol.nombre == 'administrador'
        )

    # bloquea la edicion de un usuario que no es admin 
    def has_object_permission(self, request, view, obj): 
        if request.user.rol and request.user.rol.nombre == 'administrador':
            return True
        return obj == request.user
    

    