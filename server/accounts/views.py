from django.contrib import messages
from django.shortcuts import redirect, render

from .forms import CustomUserCreationForm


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
