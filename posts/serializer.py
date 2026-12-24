from .models import Post, Category
from .uploads import validate_listing_image
from rest_framework import serializers


class PostSerializer(serializers.ModelSerializer):
    def validate_image(self, image):
        return validate_listing_image(image)

    class Meta:
        model = Post
        read_only_fields = ("id","date_posted", "owner", "is_approved")
        exclude = (["owner"])

    def create(self, validated_data):
        validated_data["owner"] = self.context["request"].user

        return Post.objects.create(**validated_data)


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = "__all__"