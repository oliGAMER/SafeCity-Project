from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from core.forms import BootstrapFormMixin

User = get_user_model()


class CustomUserCreationForm(BootstrapFormMixin, UserCreationForm):
    class Meta:
        model = User
        fields = ("username", "email", "phone", "work_area", "role")

    ROLE_CHOICES = [
        ("worker", "Worker"),
        ("volunteer", "Volunteer"),
    ]

    role = forms.ChoiceField(choices=ROLE_CHOICES)


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    pass
