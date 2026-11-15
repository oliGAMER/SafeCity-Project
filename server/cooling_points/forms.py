from django import forms

from core.forms import BootstrapFormMixin

from .models import CoolingCenter


class CoolingCenterRegistrationForm(BootstrapFormMixin, forms.ModelForm):

    class Meta:
        model = CoolingCenter

        fields = [
            "name",
            "address",
            "latitude",
            "longitude",
            "capacity",
            "amenities",
        ]
        labels = {
            "name": "Center name",
            "capacity": "Capacity (people)",
        }
        help_texts = {
            "latitude": "Decimal degrees, for example 24.8607",
            "longitude": "Decimal degrees, for example 67.0011",
            "amenities": "For example: water, shade, fans, seating",
        }
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Gulshan Community Center"}),
            "address": forms.TextInput(attrs={"placeholder": "Street, area, Karachi"}),
            "amenities": forms.Textarea(attrs={"rows": 3}),
        }
