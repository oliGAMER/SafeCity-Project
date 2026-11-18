from django import forms

from core.forms import BootstrapFormMixin

from .models import MAX_RADIUS_METERS, MIN_RADIUS_METERS, RiskZone

CENTER_MISSING = "Click the zone's center on the map."


class RiskZoneForm(BootstrapFormMixin, forms.ModelForm):
    # The center is set by clicking the map, so those two fields are hidden.
    # Severity and heat index are not editable here; US-3.3 sets them.

    class Meta:
        model = RiskZone
        fields = ["name", "center_latitude", "center_longitude", "radius_meters"]
        labels = {"name": "Zone name", "radius_meters": "Radius (meters)"}
        help_texts = {
            "radius_meters": f"Between {MIN_RADIUS_METERS} and {MAX_RADIUS_METERS} meters.",
        }
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Lyari"}),
            "center_latitude": forms.HiddenInput,
            "center_longitude": forms.HiddenInput,
            "radius_meters": forms.NumberInput(
                attrs={"min": MIN_RADIUS_METERS, "max": MAX_RADIUS_METERS, "step": 50}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["center_latitude"].error_messages["required"] = CENTER_MISSING
        self.fields["center_longitude"].error_messages["required"] = CENTER_MISSING
        if not self.instance.pk:
            self.fields["radius_meters"].initial = 1000