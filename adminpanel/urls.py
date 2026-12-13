from django.urls import path
from rest_framework import routers
from . import views

urlpatterns = [
    path('me/', views.MeView.as_view(), name='admin-me'),
    path('stats/', views.StatsView.as_view(), name='admin-stats'),
]

router = routers.DefaultRouter()
router.register(r'manage/users', views.UserPanelViewSet, basename='manageusers')
router.register(r'manage/posts', views.PostPanelViewSet, basename='manageposts3')
urlpatterns += router.urls