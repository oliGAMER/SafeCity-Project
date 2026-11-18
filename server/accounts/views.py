from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .forms import (
    ChangePasswordForm,
    CustomUserCreationForm,
    ForgotPasswordForm,
    NewPasswordForm,
    ProfileForm,
)


def register(request):
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            if user.organization:
                messages.success(
                    request,
                    f"Account created. {user.organization.name} is pending verification by an admin. "
                    "Log in to continue.",
                )
            else:
                messages.success(request, "Account created. Log in to continue.")
            return redirect("accounts:login")
    else:
        form = CustomUserCreationForm()
    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile(request):
    """My profile (US-1.4). Every signed-in user edits their own details here."""
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile saved.")
            # Redirect so the page (and the name in the top bar) reloads with the saved details.
            return redirect("accounts:profile")
    else:
        form = ProfileForm(instance=request.user)
    return render(request, "accounts/profile.html", {"form": form})


# US-1.3: Django's built-in password views, pointed at our templates and forms.
# Django makes the reset links: each one works once (it stops working as soon as
# the password changes) and expires after PASSWORD_RESET_TIMEOUT (30 minutes).

class ChangePasswordView(SuccessMessageMixin, auth_views.PasswordChangeView):
    """Logged-in users change their password; Django asks for the current one first."""

    template_name = "accounts/password_change.html"
    form_class = ChangePasswordForm
    success_url = reverse_lazy("accounts:profile")
    success_message = "Password changed."


class ForgotPasswordView(auth_views.PasswordResetView):
    """Emails a reset link. The next page looks the same whether or not the email
    has an account, so nobody can use this page to find out who is registered."""

    template_name = "accounts/password_reset.html"
    form_class = ForgotPasswordForm
    subject_template_name = "accounts/email/password_reset_subject.txt"
    email_template_name = "accounts/email/password_reset.txt"
    success_url = reverse_lazy("accounts:password_reset_done")


class ForgotPasswordDoneView(auth_views.PasswordResetDoneView):
    template_name = "accounts/password_reset_done.html"


class SetNewPasswordView(SuccessMessageMixin, auth_views.PasswordResetConfirmView):
    """Opened from the emailed link; shows an error page if the link is used or expired."""

    template_name = "accounts/password_reset_confirm.html"
    form_class = NewPasswordForm
    success_url = reverse_lazy("accounts:login")
    success_message = "Password reset. Log in with your new password."
