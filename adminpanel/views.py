from rest_framework.response import Response

from .serializer import UserSerializer
from rest_framework import viewsets, permissions, status
from .permissions import IsSuperUser
from django.contrib.auth.models import User

class AdminPanelViewSet(viewsets.ModelViewSet):

    def get_permissions(self):
        if self.action in ["destroy", "create"]:
            return [permissions.IsAuthenticated(), IsSuperUser()]

        return [permissions.IsAdminUser()]

    def list(self, request):
        users = User.objects.all()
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
        pass

    def update(self, request, pk):
        pass

    def partial_update(self, request, pk):
        pass

    def destroy(self, request, pk):
        pass

