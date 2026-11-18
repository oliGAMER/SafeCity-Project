import json

from django import forms
from django.core.exceptions import ValidationError

from core.forms import BootstrapFormMixin

from .models import RiskZone


class RiskZoneForm(BootstrapFormMixin, forms.ModelForm):
    # Filled in by the map script on the page; severity and heat index are set by US-3.3.
    boundary = forms.CharField(
        widget=forms.HiddenInput,
        error_messages={"required": "Draw the zone on the map."},
    )

    class Meta:
        model = RiskZone
        fields = ["name", "boundary"]
        labels = {"name": "Zone name"}
        widgets = {"name": forms.TextInput(attrs={"placeholder": "e.g. Lyari"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["boundary"] = json.dumps(self.instance.boundary)

    def clean_boundary(self):
        try:
            return json.loads(self.cleaned_data["boundary"])
        except json.JSONDecodeError:
            raise ValidationError("Draw the zone on the map.")
