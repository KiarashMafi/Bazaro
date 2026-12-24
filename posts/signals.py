from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .models import Post


def delete_image_file(name, storage, exclude_pk=None):
    """Delete a stored image only if no other post still references it."""
    if not name:
        return
    references = Post.objects.filter(image=name)
    if exclude_pk is not None:
        references = references.exclude(pk=exclude_pk)
    if references.exists():
        return
    storage.delete(name)


@receiver(pre_save, sender=Post)
def remember_previous_image(sender, instance, **kwargs):
    if instance.pk:
        instance._previous_image_name = (
            Post.objects.filter(pk=instance.pk)
            .values_list("image", flat=True)
            .first()
            or ""
        )
    else:
        instance._previous_image_name = ""


@receiver(post_save, sender=Post)
def delete_replaced_image(sender, instance, **kwargs):
    previous = getattr(instance, "_previous_image_name", "")
    if previous and previous != instance.image.name:
        delete_image_file(
            previous, instance.image.storage, exclude_pk=instance.pk
        )


@receiver(post_delete, sender=Post)
def delete_post_image(sender, instance, **kwargs):
    """Clean up the image when a post is deleted directly or via cascade."""
    delete_image_file(instance.image.name, instance.image.storage)
