from django.urls import path
from rest_framework import routers
from . import views

urlpatterns = [
    path('summary/', views.AdminSummaryView.as_view(), name='admin-summary'),
]

router = routers.DefaultRouter()
router.register(r'manage/users', views.UserPanelViewSet, basename='manageusers')
router.register(r'manage/posts', views.PostPanelViewSet, basename='manageposts')
urlpatterns += router.urls