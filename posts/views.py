from django.contrib.auth.models import User
from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from .serializer import PostSerializer
from accounts.permissions import IsOwner

class PostsViewSet(viewsets.ModelViewSet):
    def get_permissions(self):
        if self.action == "create":
            return [AllowAny()]

        return [IsAuthenticated(), IsOwner()]

    def list(self, request):
        user = User.objects.get(id=self.request.user.id)
        serializer = PostSerializer(user)
        return Response(serializer.data)

    def create(self, request):
        data = request.data
        serializer = PostSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def retrieve(self, request, pk=None):
        user = User.objects.get(id=pk)
        serializer = PostSerializer(user)
        serializer.is_valid(raise_exception=True)
        self.check_object_permissions(request, user)
        return Response(serializer.data)

    def partial_update(self, request, pk):
        user = User.objects.get(id=pk)
        serializer = PostSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        self.check_object_permissions(request, user)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, pk=None):
        user = User.objects.get(id=pk)
        self.check_object_permissions(request, user)
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
