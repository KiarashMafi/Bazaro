from rest_framework.permissions import BasePermission

class IsSuperUser(BasePermission):
    def has_permission(self, request, view, obj=None):
        return bool(
            request.user and
            request.user.is_superuser and
            request.user.is_authenticated
        )