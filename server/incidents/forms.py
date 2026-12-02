from django import forms
from django.core.exceptions import ValidationError

from accounts.phone import normalize_phone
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
        fields = ["latitude", "longitude", "victim_status", "note", "reporter_contact"]
        widgets = {
            # Filled in by tapping the map or "Use my location" (incidents/js/report_map.js).
            "latitude": forms.HiddenInput(),
            "longitude": forms.HiddenInput(),
            "note": forms.Textarea(attrs={"rows": 2, "placeholder": "e.g. Rickshaw driver collapsed at the bus stop"}),
            "reporter_contact": forms.TextInput(attrs={
                "type": "tel", "inputmode": "tel", "autocomplete": "tel", "placeholder": "e.g. 0300 1234567",
            }),
        }
        labels = {"note": "Note", "reporter_contact": "Your phone number"}
        help_texts = {
            "reporter_contact": "So the center that helps can call you back. Only the centers asked to help can see it.",
        }

    # Used by the map to outline Karachi.
    karachi_bounds = KARACHI_BOUNDS

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # A missing pin is reported once, clearly, in clean() instead of as two hidden-field errors.
        self.fields["latitude"].required = False
        self.fields["longitude"].required = False

    def clean_reporter_contact(self):
        value = self.cleaned_data["reporter_contact"].strip()
        if not value:
            return ""
        phone = normalize_phone(value)
        if phone is None:
            raise ValidationError("Enter a Pakistani mobile number, like 0300 1234567, or leave it empty.")
        return phone  # saved as 03001234567

    def clean(self):
        cleaned_data = super().clean()
        latitude, longitude = cleaned_data.get("latitude"), cleaned_data.get("longitude")
        if latitude is None or longitude is None:
            raise ValidationError("Tap the map (or use your location) to show where the person is.")
        if not is_in_karachi(latitude, longitude):
            raise ValidationError("The pin must be inside Karachi. Tap a place inside the outlined area.")
        return cleaned_data
