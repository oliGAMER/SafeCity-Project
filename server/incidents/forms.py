from django import forms
from django.core.exceptions import ValidationError

from accounts.phone import normalize_phone
from cooling_points.models import KARACHI_BOUNDS, is_in_karachi
from core.forms import BootstrapFormMixin

from . import translations
from .models import IncidentReport


class IncidentReportForm(BootstrapFormMixin, forms.ModelForm):
    """Report an emergency (US-4.1): a map pin, the victim's status and an optional note.

    Its text is English or Urdu (lang=), from incidents/translations.py.
    """

    victim_status = forms.ChoiceField(choices=IncidentReport.VictimStatus.choices, widget=forms.RadioSelect)

    class Meta:
        model = IncidentReport
        fields = ["latitude", "longitude", "victim_status", "note", "reporter_contact"]
        widgets = {
            # Filled in by tapping the map or "Use my location" (incidents/js/report_map.js).
            "latitude": forms.HiddenInput(),
            "longitude": forms.HiddenInput(),
            "note": forms.Textarea(attrs={"rows": 2}),
            "reporter_contact": forms.TextInput(attrs={"type": "tel", "inputmode": "tel", "autocomplete": "tel"}),
        }

    # Used by the map to outline Karachi.
    karachi_bounds = KARACHI_BOUNDS

    def __init__(self, *args, lang=translations.DEFAULT, **kwargs):
        super().__init__(*args, **kwargs)
        self.say = say = translations.texts(lang)
        # A missing pin is reported once, clearly, in clean() instead of as two hidden-field errors.
        self.fields["latitude"].required = False
        self.fields["longitude"].required = False

        status = self.fields["victim_status"]
        status.label = say["victim_label"]
        status.error_messages["required"] = say["victim_required"]
        labels = translations.VICTIM_STATUS.get(lang, translations.VICTIM_STATUS["en"])
        status.choices = [(value, labels.get(value, label)) for value, label in IncidentReport.VictimStatus.choices]

        note = self.fields["note"]
        note.label = say["note_label"]
        note.widget.attrs["placeholder"] = say["note_placeholder"]

        phone = self.fields["reporter_contact"]
        phone.label = say["phone_label"]
        phone.help_text = say["phone_help"]
        phone.widget.attrs["placeholder"] = say["phone_placeholder"]

    def clean_reporter_contact(self):
        value = self.cleaned_data["reporter_contact"].strip()
        if not value:
            return ""
        phone = normalize_phone(value)
        if phone is None:
            raise ValidationError(self.say["error_phone"])
        return phone  # saved as 03001234567

    def clean(self):
        cleaned_data = super().clean()
        latitude, longitude = cleaned_data.get("latitude"), cleaned_data.get("longitude")
        if latitude is None or longitude is None:
            raise ValidationError(self.say["error_no_pin"])
        if not is_in_karachi(latitude, longitude):
            raise ValidationError(self.say["error_outside"])
        return cleaned_data
