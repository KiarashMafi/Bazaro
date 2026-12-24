from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializer import UserSerializer
from .permissions import IsSameUser
from .tokens import (
    RevocableTokenObtainPairSerializer,
    blacklist_refresh_token,
    revoke_user_tokens,
)

class UserViewSet(viewsets.ModelViewSet):
    def get_permissions(self):
        if self.action == "create":
            return [AllowAny()]

        return [IsAuthenticated(), IsSameUser()]


    def create(self, request):
        data = request.data
        serializer = UserSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def retrieve(self, request, pk=None):
        user = get_object_or_404(User, id=pk)
        serializer = UserSerializer(user)
        self.check_object_permissions(request, user)
        return Response(serializer.data)

    def partial_update(self, request, pk):
        user = get_object_or_404(User, id=pk)
        serializer = UserSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        self.check_object_permissions(request, user)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, pk=None):
        user = get_object_or_404(User, id=pk)
        self.check_object_permissions(request, user)
        revoke_user_tokens(user)
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RevocableTokenObtainPairView(TokenObtainPairView):
    serializer_class = RevocableTokenObtainPairSerializer


class LogoutView(APIView):
    """Revoke the submitted refresh token and all tokens for the signed-in user."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh = request.data.get("refresh")
        if not refresh:
            return Response(
                {"detail": "A refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            blacklist_refresh_token(refresh, user=request.user)
        except (TokenError, ValueError, TypeError):
            return Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        revoke_user_tokens(request.user)
        return Response(status=status.HTTP_205_RESET_CONTENT)
