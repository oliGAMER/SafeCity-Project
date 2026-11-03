from django import forms
from .models import CoolingCenter


class CoolingCenterRegistrationForm(forms.ModelForm):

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