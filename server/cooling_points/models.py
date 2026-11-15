from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError

# A rectangle around Karachi Division. Centers must be pinned inside it (US-2.1).
KARACHI_BOUNDS = {"south": 24.75, "north": 25.65, "west": 66.65, "east": 67.60}


def is_in_karachi(latitude, longitude):
    b = KARACHI_BOUNDS
    return b["south"] <= float(latitude) <= b["north"] and b["west"] <= float(longitude) <= b["east"]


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
    # The checkboxes on the register form; saved into `amenities` as "Water, Shade, ...".
    AMENITY_CHOICES = [
        ("water", "Water"),
        ("shade", "Shade"),
        ("seating", "Seating"),
        ("fans", "Fans"),
        ("washroom", "Washroom"),
        ("first_aid", "First aid"),
    ]
    name = models.CharField(max_length=100)
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="cooling_centers"
    )
    # The organization of the volunteer who registered it (ERD: organization runs centers).
    # Who can edit a center still depends on `manager`.
    organization = models.ForeignKey(
        "accounts.Organization",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="centers",
    )
    address = models.CharField(max_length=255)
    capacity = models.PositiveIntegerField()
    current_occupancy = models.PositiveIntegerField(default=0)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.DecimalField(max_digits=9, decimal_places=6, validators=[MinValueValidator(-180), MaxValueValidator(180)])
    operating_hours = models.CharField(max_length=100, blank=True)  # e.g. "9:00 am - 7:00 pm"
    amenities = models.TextField(blank=True)  # e.g. "Water, Shade, Seating"
    is_archived = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="closed") # status of cooling center
    approval_status = models.CharField(max_length=10, choices=APPROVAL_CHOICES, default="pending") # approval of admin

    def clean(self):
        super().clean() # clean inherited stuff
        errors = {}
        # Skip a check when its field is empty; the form already reports that.
        if self.capacity is not None and self.current_occupancy > self.capacity:
            errors["capacity"] = "Capacity cannot be lower than current occupancy."
        if (
            self.latitude is not None
            and self.longitude is not None
            and not is_in_karachi(self.latitude, self.longitude)
        ):
            errors["latitude"] = "The pin must be inside Karachi. Place it inside the outlined area on the map."
        if errors:
            raise ValidationError(errors)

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
