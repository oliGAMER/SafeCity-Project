from django.shortcuts import render, redirect
from .forms import CustomUserCreationForm
from django.http import HttpResponse, HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from .decorators import role_required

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

@login_required 
def protected_page(request):
    return HttpResponse("Welcome to the protected page!")

@role_required("volunteer")
def volunteer_view(request):
        return HttpResponse("Welcome")