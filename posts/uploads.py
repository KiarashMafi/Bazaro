from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_IMAGE_DIMENSION = 5000
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP", "GIF"}


def validate_listing_image(image):
    """Reject oversized, corrupted, or unsupported listing images."""
    if image.size > MAX_IMAGE_BYTES:
        raise serializers.ValidationError(
            f"Image is too large. Maximum size is {MAX_IMAGE_BYTES // (1024 * 1024)} MB."
        )

    image.seek(0)
    try:
        with Image.open(image) as opened:
            opened.verify()
            fmt = opened.format
            width, height = opened.size
    except (UnidentifiedImageError, OSError, ValueError):
        raise serializers.ValidationError("Upload a valid image file.")

    if fmt not in ALLOWED_IMAGE_FORMATS:
        raise serializers.ValidationError(
            "Unsupported image format. Use JPEG, PNG, WEBP, or GIF."
        )
    if width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
        raise serializers.ValidationError(
            f"Image dimensions must not exceed {MAX_IMAGE_DIMENSION} pixels."
        )

    image.seek(0)
    return image
