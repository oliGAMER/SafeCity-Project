from django.urls import path 
from django.contrib.auth.views import LoginView, LogoutView
from .forms import LoginForm
from .views import (
    ChangePasswordView,
    ForgotPasswordDoneView,
    ForgotPasswordView,
    SetNewPasswordView,
    profile,
    register,
)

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

    # US-1.3: change a password, or reset a forgotten one with an emailed link.
    path("password/change/", ChangePasswordView.as_view(), name="password_change"),
    path("password/forgot/", ForgotPasswordView.as_view(), name="password_reset"),
    path("password/forgot/sent/", ForgotPasswordDoneView.as_view(), name="password_reset_done"),
    path("password/reset/<uidb64>/<token>/", SetNewPasswordView.as_view(), name="password_reset_confirm"),
]

