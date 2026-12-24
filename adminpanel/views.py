from rest_framework.response import Response
from rest_framework.views import APIView
from posts.models import Category, Post
from .serializer import UserSerializer, CreateUserSerializer, PostSerializer
from rest_framework import viewsets, permissions, status
from .permissions import IsSuperUser
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404

class UserPanelViewSet(viewsets.ModelViewSet):

    def get_permissions(self):
        if self.action in ["destroy", "create"]:
            return [permissions.IsAuthenticated(), IsSuperUser()]

        return [permissions.IsAdminUser()]

    def list(self, request):
        users = User.objects.filter(is_staff=False)
        is_active = request.query_params.get('is_active')
        if is_active in {'true', 'false', '1', '0'}:
            users = users.filter(is_active=is_active.lower() in {'true', '1'})
        users = users.order_by('-date_joined', '-id')
        page = self.paginate_queryset(users)
        if page is not None:
            serializer = UserSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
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
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class PostPanelViewSet(viewsets.ModelViewSet):

    def get_permissions(self):
        if self.action in ["create"]:
            return [permissions.IsAuthenticated(), IsSuperUser()]

        return [permissions.IsAdminUser()]

    def list(self, request):
        posts = Post.objects.all()
        is_approved = request.query_params.get('is_approved')
        if is_approved in {'true', 'false', '1', '0'}:
            posts = posts.filter(is_approved=is_approved.lower() in {'true', '1'})
        posts = posts.order_by('-date_posted', '-id')
        page = self.paginate_queryset(posts)
        if page is not None:
            serializer = PostSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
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


class AdminSummaryView(APIView):
    """Small, accurate totals for the admin dashboard without loading all rows."""

    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        posts = Post.objects.all()
        users = User.objects.filter(is_staff=False)
        return Response(
            {
                "posts": {
                    "total": posts.count(),
                    "approved": posts.filter(is_approved=True).count(),
                    "pending": posts.filter(is_approved=False).count(),
                },
                "users": {
                    "total": users.count(),
                    "active": users.filter(is_active=True).count(),
                    "inactive": users.filter(is_active=False).count(),
                    "with_listings": users.filter(posts__isnull=False)
                    .distinct()
                    .count(),
                },
                "categories": Category.objects.count(),
            }
        )
