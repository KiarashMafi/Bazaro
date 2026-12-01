from .models import Post
from rest_framework import serializers


class PostSerializer(serializers.ModelSerializer):
    class Meta:
        model = Post
        fields = "__all__"
        read_only_fields = ("id","date_posted", "owner")

    def create(self, validated_data):
        validated_data["owner"] = self.context["request"].user

        return Post.objects.create(**validated_data)

