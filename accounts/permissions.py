from rest_framework.permissions import BasePermission


class IsSameUser(BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj == request.user

class IsOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.owner == request.user