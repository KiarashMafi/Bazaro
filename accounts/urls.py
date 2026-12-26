from django.urls import path
from rest_framework import routers
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from . import views


urlpatterns = [
    path('auth/login', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/logout', views.LogoutView.as_view(), name='token_logout'),
]

router = routers.DefaultRouter()
router.register(r'manage', views.UserViewSet, basename='manage')
urlpatterns += router.urls