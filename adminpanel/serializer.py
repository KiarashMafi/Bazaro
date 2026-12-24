from django.contrib.auth.models import User
from rest_framework import serializers
from posts.models import Post
from posts.uploads import validate_listing_image


class PostSerializer(serializers.ModelSerializer):
    def validate_image(self, image):
        return validate_listing_image(image)

    class Meta:
        model = Post
        fields = "__all__"
        read_only_fields = ("id", "date_posted")


class UserSerializer(serializers.ModelSerializer):
    posts = serializers.SerializerMethodField()

    class Meta:
        model = User
        exclude = ('password', "is_superuser", "is_staff", "groups", "user_permissions")
        read_only_fields = ("id", "date_joined", "last_login")

    def get_posts(self, obj):
        if self.context.get("pk"):
            serializer = PostSerializer(obj.posts.all(), many=True)
            return serializer.data
        return None

class CreateUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    class Meta:
        model = User
        fields = ('username', 'email', 'password')
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


