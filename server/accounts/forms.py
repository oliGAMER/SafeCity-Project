from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q

from core.forms import BootstrapFormMixin

from .models import Organization
from .phone import normalize_phone

User = get_user_model()


class CustomUserCreationForm(BootstrapFormMixin, UserCreationForm):
    """Sign-up form (US-1.1).

    People give a phone number, an email, or both, and can log in with either
    (accounts/backends.py). There is no username box: save() fills Django's
    username with the email, or with the phone number when there is no email.
    Volunteers also name the organization that runs their center.
    """

    ROLE_CHOICES = [
        (User.RoleChoices.WORKER, "Outdoor worker"),
        (User.RoleChoices.VOLUNTEER, "Cooling center volunteer"),
    ]

    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"placeholder": "e.g. Ali Raza", "autocomplete": "name"}),
    )
    email = forms.EmailField(
        required=False,
        max_length=150,  # can become the username, which holds at most 150 characters
        widget=forms.EmailInput(attrs={"placeholder": "name@example.com", "autocomplete": "email"}),
    )
    phone = forms.CharField(
        required=False,
        label="Phone number",
        help_text="Give an email, a phone number, or both. You can log in with either.",
        widget=forms.TextInput(
            attrs={"placeholder": "03xx xxxxxxx", "autocomplete": "tel", "inputmode": "tel"}
        ),
    )
    role = forms.ChoiceField(
        label="I am a",
        choices=ROLE_CHOICES,
        initial=User.RoleChoices.WORKER,
        widget=forms.RadioSelect,
    )
    organization_name = forms.CharField(
        required=False,
        max_length=150,
        help_text="The group that runs your cooling center, such as Edhi Foundation "
        "or a local mosque. An admin will verify it.",
        widget=forms.TextInput(
            attrs={"placeholder": "e.g. Edhi Foundation", "autocomplete": "organization"}
        ),
    )

    class Meta:
        model = User
        fields = ("email", "phone", "role")

    field_order = [
        "full_name", "email", "phone", "password1", "password2", "role", "organization_name",
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password2"].label = "Confirm password"
        # These aren't required on their own, but clean() needs some of them,
        # so the field partial shouldn't label them "(optional)".
        for name in ("email", "phone", "organization_name"):
            self.fields[name].hide_optional = True

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if email and User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).exists():
            raise ValidationError("An account with this email already exists. Log in instead.")
        return email

    def clean_phone(self):
        if not self.cleaned_data["phone"].strip():
            return ""
        phone = normalize_phone(self.cleaned_data["phone"])
        if phone is None:
            raise ValidationError("Enter a Pakistani mobile number, like 0300 1234567.")
        if User.objects.filter(Q(phone=phone) | Q(username=phone)).exists():
            raise ValidationError("An account with this phone number already exists. Log in instead.")
        return phone  # always saved as 03001234567

    def clean(self):
        cleaned_data = super().clean()
        gave_contact = cleaned_data.get("email") or cleaned_data.get("phone")
        if not gave_contact and not self.has_error("email") and not self.has_error("phone"):
            self.add_error("phone", "Give a phone number or an email so you can log in.")
        if (
            cleaned_data.get("role") == User.RoleChoices.VOLUNTEER
            and not cleaned_data.get("organization_name")
        ):
            self.add_error(
                "organization_name", "Enter the name of the organization that runs your center."
            )
        return cleaned_data

    @transaction.atomic  # the organization and the user are saved together or not at all
    def save(self, commit=True):
        user = super().save(commit=False)
        email, phone = self.cleaned_data["email"], self.cleaned_data["phone"]
        user.username = email or phone
        user.set_full_name(self.cleaned_data["full_name"])
        if user.role == User.RoleChoices.VOLUNTEER:
            # A new organization each time, starting as pending. Volunteers can't join
            # an existing one by typing its name; an admin adds them in Django admin.
            user.organization = Organization.objects.create(
                name=self.cleaned_data["organization_name"],
                contact_info=phone or email,
            )
        if commit:
            user.save()
        return user


class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    """My profile (US-1.4): edit your own name, phone number and work area.

    Email and role are not in the form, so a user can't change them here.
    """

    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "name"}),
    )
    phone = forms.CharField(
        required=False,
        label="Phone number",
        widget=forms.TextInput(
            attrs={"placeholder": "03xx xxxxxxx", "autocomplete": "tel", "inputmode": "tel"}
        ),
    )

    class Meta:
        model = User
        fields = ("phone", "work_area")
        widgets = {"work_area": forms.TextInput(attrs={"placeholder": "e.g. Saddar"})}
        help_texts = {"work_area": "The part of Karachi where you usually work."}

    field_order = ["full_name", "phone", "work_area"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["full_name"].initial = self.instance.get_full_name()
        # Remember the number before the form changes it (see save()).
        self.phone_before = self.instance.phone
        # Without an email, the phone number is the only way this person can log in.
        if not self.instance.email:
            self.fields["phone"].required = True

    def clean_phone(self):
        if not self.cleaned_data["phone"].strip():
            return ""
        phone = normalize_phone(self.cleaned_data["phone"])
        if phone is None:
            raise ValidationError("Enter a Pakistani mobile number, like 0300 1234567.")
        taken = User.objects.filter(Q(phone=phone) | Q(username=phone)).exclude(pk=self.instance.pk)
        if taken.exists():
            raise ValidationError("Another account already uses this phone number.")
        return phone

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_full_name(self.cleaned_data["full_name"])
        # People who signed up with only a phone have that number as their username;
        # keep it in step so the old number is freed up.
        if self.phone_before and user.username == self.phone_before:
            user.username = user.phone
        if commit:
            user.save()
        return user


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    """Log in with an email or phone number; accounts/backends.py finds the account."""

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "That email or phone number and password don't match. Check both and try again.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Email or phone number"
        self.fields["username"].widget.attrs["placeholder"] = "name@example.com or 03xx xxxxxxx"


# US-1.3: Django's own password forms, styled with Bootstrap and relabelled.

class ChangePasswordForm(BootstrapFormMixin, PasswordChangeForm):
    """Change password while logged in. Django checks the current password first."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].label = "Current password"
        self.fields["new_password2"].label = "Confirm new password"


class ForgotPasswordForm(BootstrapFormMixin, PasswordResetForm):
    """Ask for a reset link by email. Django sends it only if an account has that email."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].widget.attrs["placeholder"] = "name@example.com"


class NewPasswordForm(BootstrapFormMixin, SetPasswordForm):
    """Choose a new password after opening a reset link."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password2"].label = "Confirm new password"
