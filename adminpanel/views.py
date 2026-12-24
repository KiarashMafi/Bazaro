from rest_framework.response import Response
from posts.models import Post
from .serializer import UserSerializer, CreateUserSerializer, PostSerializer
from rest_framework import viewsets, permissions, status
from .permissions import IsSuperUser
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from accounts.tokens import revoke_user_tokens

class UserPanelViewSet(viewsets.ModelViewSet):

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
        serializer = CreateUserSerializer(data=data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def retrieve(self, request, pk):
        user = get_object_or_404(User, id=pk, is_staff=False)
        serializer = UserSerializer(user, context={"pk": pk})
        return Response(serializer.data)

    def partial_update(self, request, pk):
        user = get_object_or_404(User, id=pk, is_staff=False)
        serializer = UserSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, pk):
        user = get_object_or_404(User, id=pk, is_staff=False)
        revoke_user_tokens(user)
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class PostPanelViewSet(viewsets.ModelViewSet):

    def get_permissions(self):
        if self.action in ["create"]:
            return [permissions.IsAuthenticated(), IsSuperUser()]

        return [permissions.IsAdminUser()]

    def list(self, request):
        posts = Post.objects.all()
        serializer = PostSerializer(posts, many=True)
        return Response(serializer.data)

    def create(self, request):
        data = request.data
        serializer = PostSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def retrieve(self, request, pk):
        post = get_object_or_404(Post, id=pk)
        serializer = PostSerializer(post)
        return Response(serializer.data)

    def partial_update(self, request, pk):
        post = get_object_or_404(Post, id=pk)
        serializer = PostSerializer(post, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, pk):
        post = get_object_or_404(Post, id=pk)
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
