from django.shortcuts import render, redirect
from .forms import CustomUserCreationForm

# Create your views here.
def home(request):
    return render(request, "core/home.html")

def register(request):
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("accounts:login")
    else:
        form = CustomUserCreationForm()
    return render(request, "core/register.html", {"form": form})