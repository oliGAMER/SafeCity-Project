from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class SafeCityUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        # Superusers run the admin pages, so `createsuperuser` gives them the admin role.
        extra_fields.setdefault("role", self.model.RoleChoices.ADMIN)
        return super().create_superuser(username, email, password, **extra_fields)


class Organization(models.Model):
    """A group that runs cooling centers: an NGO, mosque, shop or government office.

    Volunteers are its members (user.organization). Every organization starts as
    pending until an admin verifies it in Django admin.
    """

    class VerificationStatus(models.TextChoices):
        PENDING = "pending", "Pending verification"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"

    name = models.CharField(max_length=150)
    contact_info = models.CharField(max_length=255, blank=True)
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
    )

    def __str__(self):
        return self.name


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

    # Workers and admins have no organization, so the link is optional.
    # PROTECT: an organization that still has members can't be deleted.
    organization = models.ForeignKey(
        Organization,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="members",
    )

    objects = SafeCityUserManager()

    def set_full_name(self, full_name):
        """Store "Muhammad Ali Raza" as first_name "Muhammad", last_name "Ali Raza".

        Django's get_full_name() joins them back together.
        """
        self.first_name, _, self.last_name = full_name.strip().partition(" ")
