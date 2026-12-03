from rest_framework.response import Response

from .serializer import UserSerializer
from rest_framework import viewsets, permissions, status
from .permissions import IsSuperUser
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404

class AdminPanelViewSet(viewsets.ModelViewSet):

    def get_permissions(self):
        if self.action in ["destroy", "create"]:
            return [permissions.IsAuthenticated(), IsSuperUser()]

        return [permissions.IsAdminUser()]

    def list(self, request):
        users = User.objects.filter(is_staff=False)
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

    def create(self, request):
        data = request.data
        serializer = UserSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def retrieve(self, request, pk):
        user = get_object_or_404(User, id=pk, is_staff=False)
        serializer = UserSerializer(user)
        return Response(serializer.data)

    def update(self, request, pk):
        pass

    def partial_update(self, request, pk):
        user = get_object_or_404(User, id=pk, is_staff=False)
        serializer = UserSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, pk):
        user = User.objects.get(id=pk)
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

