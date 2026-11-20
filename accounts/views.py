from django.contrib.auth.models import User
from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from .serializer import UserSerializer
from .permissions import IsOwner

class UserViewSet(viewsets.ModelViewSet):
    def get_permissions(self):
        if self.action == "create":
            return [AllowAny()]

        return [IsAuthenticated(), IsOwner()]


    def create(self, request):
        data = request.data
        serializer = UserSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def retrieve(self, request, pk=None):
        user = User.objects.get(id=pk)
        serializer = UserSerializer(user)
        self.check_object_permissions(request, serializer)
        return Response(serializer.data)

    def partial_update(self, request):
        user = User.objects.get(username=request.data["username"])
        serializer = UserSerializer(user, data=request.data)
        self.check_object_permissions(request, serializer)

        if serializer.is_valid():
            serializer.update(user, request.data)
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request):
        user = User.objects.get(username=request.data["username"])
        self.check_object_permissions(request, user)
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
