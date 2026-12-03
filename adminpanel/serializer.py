from django.contrib.auth.models import User
from rest_framework import serializers
from posts.models import Post

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        exclude = ('password', "is_superuser", "is_staff", "groups", "user_permissions")
        read_only_fields = ("id", "date_joined", "last_login")


class CreateUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    class Meta:
        model = User
        fields = ('username', 'email', 'password')
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class PostSerializer(serializers.ModelSerializer):
    class Meta:
        model = Post
        fields = "__all__"
        read_only_fields = ("id", "date_posted")
