from django.urls import path
from rest_framework import routers
from . import views

urlpatterns = [

]

router = routers.DefaultRouter()
router.register(r'manage', views.PostsViewSet, basename='manage')
router.register(r'feed', views.FeedViewSet, basename='feed')
urlpatterns += router.urls