from django import forms
from django.core.exceptions import ValidationError

from cooling_points.models import KARACHI_BOUNDS, is_in_karachi
from core.forms import BootstrapFormMixin

from .models import IncidentReport


class IncidentReportForm(BootstrapFormMixin, forms.ModelForm):
    """Report an emergency (US-4.1): a map pin, the victim's status and an optional note."""

    victim_status = forms.ChoiceField(
        choices=IncidentReport.VictimStatus.choices,
        widget=forms.RadioSelect,
        label="How is the person?",
        error_messages={"required": "Choose how the person is."},
    )

    class Meta:
        model = IncidentReport
        fields = ["latitude", "longitude", "victim_status", "note"]
        widgets = {
            # Filled in by tapping the map or "Use my location" (incidents/js/report_map.js).
            "latitude": forms.HiddenInput(),
            "longitude": forms.HiddenInput(),
            "note": forms.Textarea(attrs={"rows": 2, "placeholder": "e.g. Rickshaw driver collapsed at the bus stop"}),
        }
        labels = {"note": "Note"}

    # Used by the map to outline Karachi.
    karachi_bounds = KARACHI_BOUNDS

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # A missing pin is reported once, clearly, in clean() instead of as two hidden-field errors.
        self.fields["latitude"].required = False
        self.fields["longitude"].required = False

    def clean(self):
        cleaned_data = super().clean()
        latitude, longitude = cleaned_data.get("latitude"), cleaned_data.get("longitude")
        if latitude is None or longitude is None:
            raise ValidationError("Tap the map (or use your location) to show where the person is.")
        if not is_in_karachi(latitude, longitude):
            raise ValidationError("The pin must be inside Karachi. Tap a place inside the outlined area.")
        return cleaned_data
