from django.contrib.auth.models import AbstractUser
from django.db import models
class User(AbstractUser):
    class RoleChoices(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        VOLUNTEER = 'volunteer', 'volunteer'
        WORKER = 'worker', 'worker'

    role = models.CharField(
        max_length=20,
        choices=RoleChoices.choices,
        default=RoleChoices.WORKER, 
    )

    phone = models.CharField(max_length=20, blank=True)
    work_area = models.CharField(max_length=100, blank=True)