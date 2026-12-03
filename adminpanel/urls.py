from django.urls import path
from rest_framework import routers
from . import views

urlpatterns = [

]

router = routers.DefaultRouter()
router.register(r'manage/users', views.UserPanelViewSet, basename='manageusers')
router.register(r'manage/posts', views.PostPanelViewSet, basename='manageposts3')
urlpatterns += router.urls