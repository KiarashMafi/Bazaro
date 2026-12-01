from django.urls import path
from rest_framework import routers
from . import views

urlpatterns = [

]

router = routers.DefaultRouter()
router.register(r'manage', views.AdminPanelViewSet, basename='manage')
urlpatterns += router.urls