from django.contrib.auth.models import User
from django.db import models


class Category(models.Model):
    title = models.CharField(max_length=100)
    def __str__(self):
        return self.title

class Post(models.Model):
    title = models.CharField(max_length=200)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    image = models.ImageField(upload_to='posts/media/')
    description = models.TextField()
    category = models.ForeignKey('Category', on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=100, decimal_places=2)
    date_posted = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    is_approved = models.BooleanField(default=False)

    def __str__(self):
        return self.title