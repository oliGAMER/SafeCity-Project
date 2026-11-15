from django.urls import path 
from django.contrib.auth.views import LoginView, LogoutView
from .forms import LoginForm
from .views import profile, register

app_name = "accounts"

urlpatterns = [
    path(
        "login/",
        LoginView.as_view(template_name="accounts/login.html", authentication_form=LoginForm),
        name="login"
    ),

    path(
        "logout/",
        LogoutView.as_view(next_page="/"),
        name="logout"
    ),
    
    path("register/", register, name="register"),
    path("profile/", profile, name="profile"),
]

