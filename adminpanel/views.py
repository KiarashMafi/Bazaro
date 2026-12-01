from django.shortcuts import render
from rest_framework import viewsets, permissions
from .permissions import IsSuperUser

class AdminPanelViewSet(viewsets.ModelViewSet):

    def get_permissions(self):
        if self.action in ["destroy", "create"]:
            return [permissions.IsAuthenticated(), IsSuperUser()]

        return [permissions.IsAdminUser()]

    def list(self, request):
        pass

    def create(self, request):
        pass

    def retrieve(self, request, pk):
        pass

    def update(self, request, pk):
        pass

    def partial_update(self, request, pk):
        pass

    def destroy(self, request, pk):
        pass

