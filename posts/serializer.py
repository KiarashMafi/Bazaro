from .models import Post
from rest_framework import serializers


class PostSerializer(serializers.ModelSerializer):
    class Meta:
        model = Post
        read_only_fields = ("id","date_posted", "owner", "is_approved")
        exclude = ("id", "owner")

    def create(self, validated_data):
        validated_data["owner"] = self.context["request"].user

        return Post.objects.create(**validated_data)

