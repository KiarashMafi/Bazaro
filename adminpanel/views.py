from django.db.models import Count
from rest_framework.response import Response
from rest_framework.views import APIView
from posts.models import Post, Category
from .serializer import UserSerializer, CreateUserSerializer, PostSerializer
from rest_framework import viewsets, permissions, status
from .permissions import IsSuperUser
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404


class MeView(APIView):
    """Return the signed-in account and its panel capabilities."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "is_staff": user.is_staff,
            "is_superuser": user.is_superuser,
        })


class StatsView(APIView):
    """Dashboard aggregates for the admin panel."""

    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        posts = Post.objects.all()
        users = User.objects.filter(is_staff=False)
        categories = Category.objects.annotate(post_count=Count("post")).order_by(
            "-post_count", "title"
        )
        recent_posts = posts.select_related("owner", "category").order_by(
            "-date_posted"
        )[:5]

        return Response({
            "posts": {
                "total": posts.count(),
                "approved": posts.filter(is_approved=True).count(),
                "pending": posts.filter(is_approved=False).count(),
            },
            "users": {
                "total": users.count(),
                "with_listings": users.filter(posts__isnull=False).distinct().count(),
            },
            "categories": {
                "total": categories.count(),
                "breakdown": list(categories.values("id", "title", "post_count")),
            },
            "recent_posts": PostSerializer(recent_posts, many=True).data,
        })

class UserPanelViewSet(viewsets.ModelViewSet):

    def get_permissions(self):
        if self.action in ["destroy", "create"]:
            return [permissions.IsAuthenticated(), IsSuperUser()]

        return [permissions.IsAdminUser()]

    def list(self, request):
        users = User.objects.filter(is_staff=False).order_by("-date_joined")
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
        user = get_object_or_404(User, id=pk)
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class PostPanelViewSet(viewsets.ModelViewSet):

    def get_permissions(self):
        if self.action in ["create"]:
            return [permissions.IsAuthenticated(), IsSuperUser()]

        return [permissions.IsAdminUser()]

    def list(self, request):
        posts = Post.objects.select_related("owner", "category").order_by("-date_posted")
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

    def update(self, request, pk):
        return self.partial_update(request, pk)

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
