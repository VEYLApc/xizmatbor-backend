from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('client', 'Buyurtmachi'),
        ('freelancer', 'Ijrochi'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='client')

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = 'admin'
        super().save(*args, **kwargs)