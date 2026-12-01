from django import forms

from core.forms import BootstrapFormMixin

from .models import KARACHI_BOUNDS, CoolingCenter


class CoolingCenterRegistrationForm(BootstrapFormMixin, forms.ModelForm):
    """Register or edit a cooling center (US-2.1).

    The latitude and longitude boxes are filled in by clicking the map
    (cooling_points/static/cooling_points/js/pin_picker.js), or typed by hand.
    """

    amenities = forms.MultipleChoiceField(
        choices=CoolingCenter.AMENITY_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )

    class Meta:
        model = CoolingCenter

        fields = [
            "name",
            "address",
            "capacity",
            "operating_hours",
            "amenities",
            "latitude",
            "longitude",
        ]
        labels = {
            "name": "Center name",
            "capacity": "Capacity (people)",
            "operating_hours": "Opening hours",
        }
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Gulshan Community Center"}),
            "address": forms.TextInput(attrs={"placeholder": "Street, area, Karachi"}),
            "operating_hours": forms.TextInput(attrs={"placeholder": "9:00 am - 7:00 pm"}),
        }

    # Used by the map to outline Karachi and keep it in view.
    karachi_bounds = KARACHI_BOUNDS

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["operating_hours"].required = True
        # Editing: tick the boxes for what's saved, e.g. "Water, Shade" -> water, shade.
        # Also set on a POST, so changed_data only lists amenities when they really changed.
        if self.instance.pk:
            self.initial["amenities"] = self.amenity_keys(self.instance.amenities)

    @staticmethod
    def amenity_keys(saved_text):
        saved = {part.strip().lower() for part in saved_text.split(",")}
        return [key for key, label in CoolingCenter.AMENITY_CHOICES if label.lower() in saved or key in saved]

    def clean_amenities(self):
        # Store the ticked boxes as readable text, in the order of the checkboxes.
        labels = dict(CoolingCenter.AMENITY_CHOICES)
        return ", ".join(labels[key] for key, _ in CoolingCenter.AMENITY_CHOICES if key in self.cleaned_data["amenities"])
