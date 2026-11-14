from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class SafeCityUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        # Superusers run the admin pages, so `createsuperuser` gives them the admin role.
        extra_fields.setdefault("role", self.model.RoleChoices.ADMIN)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    class RoleChoices(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        VOLUNTEER = 'volunteer', 'Volunteer'
        WORKER = 'worker', 'Worker'

    role = models.CharField(
        max_length=20,
        choices=RoleChoices.choices,
        default=RoleChoices.WORKER,
    )

    phone = models.CharField(max_length=20, blank=True)
    work_area = models.CharField(max_length=100, blank=True)

    objects = SafeCityUserManager()
