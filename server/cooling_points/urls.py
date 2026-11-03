from django.urls import path
from .views import register_cooling_center

app_name = "cooling_points"

urlpatterns = [
    path("register/", register_cooling_center, name="register_cooling_center"),
]