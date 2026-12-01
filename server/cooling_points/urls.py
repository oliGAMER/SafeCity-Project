from django.urls import path
from .views import register_cooling_center, pending_cooling_centers, approve_cooling_center, reject_cooling_center, my_cooling_centers, edit_cooling_center, archive_cooling_center, nearby_cooling_centers, update_live_status, nearby_centers_data, update_low_supplies

app_name = "cooling_points"

urlpatterns = [
    path("register/", register_cooling_center, name="register_cooling_center"),
    path("pending/", pending_cooling_centers, name="pending_cooling_centers"),
    path("<int:center_id>/approve/", approve_cooling_center ,name="approve_cooling_center"),
    path("<int:center_id>/reject/", reject_cooling_center, name="reject_cooling_center"),
    path("my-centers/", my_cooling_centers, name="my_cooling_centers"),
    path("<int:center_id>/edit/",edit_cooling_center, name="edit_cooling_center"),
    path("<int:center_id>/archive/",archive_cooling_center, name="archive_cooling_center"),
    path("nearby/", nearby_cooling_centers, name="nearby_cooling_centers"),
    path("nearby/data/", nearby_centers_data, name="nearby_centers_data"),
    path("<int:center_id>/status/", update_live_status, name="update_live_status"),
    path("<int:center_id>/low-supplies/", update_low_supplies, name="update_low_supplies"),
]