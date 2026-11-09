from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
# Create your models here.
class CoolingCenter(models.Model):
    STATUS_CHOICES = [
        ("open", "Open"),
        ("full", "Full"),
        ("closed", "Closed"),
    ]
    APPROVAL_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]
    name = models.CharField(max_length=100)
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="cooling_centers"
    )
    address = models.CharField(max_length=255)
    capacity = models.PositiveIntegerField()
    current_occupancy = models.PositiveIntegerField(default=0)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.DecimalField(max_digits=9, decimal_places=6, validators=[MinValueValidator(-180), MaxValueValidator(180)])
    amenities = models.TextField(blank=True)
    is_archived = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="closed") # status of cooling center 
    approval_status = models.CharField(max_length=10, choices=APPROVAL_CHOICES, default="pending") # approval of admin

    def clean(self):
        super().clean() # clean inherited stuff
        if self.current_occupancy > self.capacity:
            raise ValidationError({
                "capacity": "Capacity cannot be lower than current occupancy."
            })

    # for string representation of the obj
    def __str__(self):
        return self.name

    # Less than or equal to capacityv
    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    current_occupancy__lte=models.F("capacity")
                ),
                name="cooling_occupancy_lte_capacity"
            )
        ]
        