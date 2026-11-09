from django.urls import path 
from django.contrib.auth.views import LoginView, LogoutView
from core.views import register

app_name = "accounts"

urlpatterns = [
    path(
        "login/",
        LoginView.as_view(template_name="accounts/login.html"),
        name="login"
    ),

    path(
        "logout/",
        LogoutView.as_view(next_page="/"),
        name="logout"
    ),
    
    path("register/", register, name="register"),
]

