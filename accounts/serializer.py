from django.contrib.auth.models import User
from rest_framework import serializers
from .tokens import revoke_user_tokens


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    class Meta:
        model = User
        fields = ('username', 'email', 'password', "first_name", "last_name")
        read_only_fields = ("is_staff", "is_superuser", "is_active", "date_joined")

    def create(self, validated_data):
        validated_data["is_active"] = False
        user = User.objects.create_user(**validated_data)
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        if password:
            instance.set_password(password)
        updated = super().update(instance, validated_data)
        if password:
            revoke_user_tokens(updated)
        return updated