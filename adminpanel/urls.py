from django.urls import path
from rest_framework import routers
from . import views

urlpatterns = [

]

router = routers.DefaultRouter()
router.register(r'manage/users', views.UserPanelViewSet, basename='manage')
urlpatterns += router.urls