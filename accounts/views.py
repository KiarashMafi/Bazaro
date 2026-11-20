from django.contrib.auth.models import User
from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.response import Response

from .serializer import UserSerializer


class RegisterViewSet(viewsets.ModelViewSet):
    def create(self, request):
        data = request.data
        serializer = UserSerializer(data=data)
        if (serializer.is_valid() and
                not User.objects.filter(email=serializer.validated_data["username"]).exists()):
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)