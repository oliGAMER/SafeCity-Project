from django.urls import path
from .views import register_cooling_center, pending_cooling_centers, approve_cooling_center, reject_cooling_center

app_name = "cooling_points"

urlpatterns = [
    path("register/", register_cooling_center, name="register_cooling_center"),
    path("pending/", pending_cooling_centers, name="pending_cooling_centers"),
    path("<int:center_id>/approve/", approve_cooling_center ,name="approve_cooling_center"),
    path("<int:center_id>/reject/", reject_cooling_center, name="reject_cooling_center")

]