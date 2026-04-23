from rest_framework import permissions


class EsPersonalAutorizado(permissions.BasePermission): 
    def has_permission(self, request, view):
        # Verificamos si es un usuario válido y tiene rol 
        roles_permitidos = ['administrador', 'personalclinico']
        return (
            request.user.is_authenticated and 
            request.user.rol and 
            request.user.rol.nombre in roles_permitidos
        )

    def has_object_permission(self, request, view, obj): 
        # El admin/personal clínico puede ver cualquier ficha
        roles_permitidos = ['administrador', 'personalclinico']
        if request.user.rol.nombre in roles_permitidos:
            return True
        #El paciente SOLO puede ver su propia ficha
        return obj.usuario_id == request.user.id
