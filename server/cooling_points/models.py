from datetime import timedelta

from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError

# A rectangle around Karachi Division. Centers must be pinned inside it (US-2.1).
KARACHI_BOUNDS = {"south": 24.75, "north": 25.65, "west": 66.65, "east": 67.60}


def is_in_karachi(latitude, longitude):
    b = KARACHI_BOUNDS
    return b["south"] <= float(latitude) <= b["north"] and b["west"] <= float(longitude) <= b["east"]


class CoolingCenterQuerySet(models.QuerySet):
    def public(self):
        """The one rule for what workers can see (US-2.2): approved and not archived.

        The public map (US-2.6) and dispatch (US-4.2) should start from this
        instead of writing their own filter.
        """
        return self.filter(approval_status="approved", is_archived=False)

    def recent_decisions_for(self, user, days=7):
        """Centers an admin approved or rejected in the last `days` days that this
        volunteer should hear about: their own, and their organization's (US-2.2)."""
        theirs = models.Q(manager=user)
        if user.organization_id:
            theirs |= models.Q(organization_id=user.organization_id)
        since = timezone.now() - timedelta(days=days)
        return self.filter(theirs, reviewed_at__gte=since, is_archived=False).order_by("-reviewed_at")

    def available_for_dispatch(self):
        """Centers that can take a new emergency (US-2.4): public, Open and below capacity.

        Dispatch (US-4.2) should start from this, so Full and Closed centers are never pinged.
        """
        return self.public().filter(status="open", current_occupancy__lt=models.F("capacity"))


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
    # Changing any of these sends an approved center back to an admin, because workers
    # rely on them to find the right place (decided 22 Nov, see the Trello card).
    REVIEWED_FIELDS = ("name", "address", "latitude", "longitude")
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
    # Amenities the volunteer marked as running low (US-2.5), e.g. "Water, First aid".
    low_supplies = models.TextField(blank=True)
    is_archived = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="closed") # status of cooling center
    approval_status = models.CharField(max_length=10, choices=APPROVAL_CHOICES, default="pending") # approval of admin
    # Set when an admin approves or rejects the center (US-2.2); the organization sees the reason.
    review_reason = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    objects = CoolingCenterQuerySet.as_manager()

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

    def needs_review_after(self, changed_fields):
        """True if an edit to `changed_fields` must go back to an admin.

        An approved center needs re-approval when its name, address or pin changes.
        A rejected center always goes back when edited: that is how it is resubmitted.
        """
        if self.approval_status == "rejected":
            return True
        return self.approval_status == "approved" and any(
            field in self.REVIEWED_FIELDS for field in changed_fields
        )

    def send_back_for_review(self):
        """Put the center back in the admin's pending queue.

        A resubmitted rejected center keeps the rejection reason and date, so the admin
        and the volunteer can see why it was rejected before. An approved center's old
        approval is cleared. Call save() afterwards (the edit view saves the form and this together).
        """
        if self.approval_status != "rejected":
            self.review_reason = ""
            self.reviewed_at = None
        self.approval_status = "pending"

    def record_decision(self, approval_status, reason):
        """Approve or reject this center, keeping the admin's reason and the time."""
        self.approval_status = approval_status
        self.review_reason = reason
        self.reviewed_at = timezone.now()
        self.save(update_fields=["approval_status", "review_reason", "reviewed_at"])

    def set_live_status(self, status=None, occupancy=None):
        """Update the status and/or the number of people inside (US-2.4).

        People inside must stay between 0 and capacity. If occupancy reaches capacity
        and the volunteer didn't pick a status, an Open center switches to Full. A center
        that was Full at capacity reopens when someone leaves; a Full chosen below capacity stays.
        """
        was_at_capacity = self.current_occupancy >= self.capacity
        if occupancy is not None:
            if not 0 <= occupancy <= self.capacity:
                raise ValidationError(
                    {"current_occupancy": f"People inside must be between 0 and {self.capacity}."}
                )
            self.current_occupancy = occupancy
        if status is not None:
            if status not in dict(self.STATUS_CHOICES):
                raise ValidationError({"status": "Choose Open, Full or Closed."})
            self.status = status
        elif self.status == "open" and self.current_occupancy >= self.capacity:
            self.status = "full"
        elif self.status == "full" and was_at_capacity and self.current_occupancy < self.capacity:
            # Full only because it reached capacity, so someone leaving reopens it.
            self.status = "open"
        self.save(update_fields=["status", "current_occupancy"])

    # for string representation of the obj
    def __str__(self):
        return self.name

    @classmethod
    def amenity_keys_in(cls, text):
        """Amenity keys named in comma-separated text: "Water, First aid" -> {"water", "first_aid"}."""
        by_label = {label.lower(): key for key, label in cls.AMENITY_CHOICES}
        return {by_label[part.strip().lower()] for part in text.split(",") if part.strip().lower() in by_label}

    def low_supply_keys(self):
        """The amenities flagged as running low that the center still offers, as keys.
        A flag for an amenity removed later is ignored, so routing never acts on it (review on #31)."""
        return self.amenity_keys_in(self.low_supplies) & self.amenity_keys_in(self.amenities)

    def amenity_status(self):
        """Each amenity this center offers, with whether it's running low (US-2.5):
        a list of (key, label, is_low), in the order the center lists them."""
        by_label = {label.lower(): key for key, label in self.AMENITY_CHOICES}
        low = self.low_supply_keys()
        status = []
        for label in (part.strip() for part in self.amenities.split(",")):
            if label:
                key = by_label.get(label.lower())
                status.append((key, label, key in low))
        return status

    def set_low_supplies(self, keys):
        """Flag these amenities as running low (an empty list clears every flag).
        Only amenities this center actually offers can be flagged."""
        offered = self.amenity_keys_in(self.amenities)
        labels = dict(self.AMENITY_CHOICES)
        self.low_supplies = ", ".join(
            labels[key] for key, _ in self.AMENITY_CHOICES if key in keys and key in offered
        )
        self.save(update_fields=["low_supplies"])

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
