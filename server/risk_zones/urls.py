from django.urls import path

from .views import archive_zone, create_zone, edit_zone, refresh_weather, zone_list

app_name = "risk_zones"

urlpatterns = [
    path("", zone_list, name="zone_list"),
    path("new/", create_zone, name="create_zone"),
    path("<int:zone_id>/edit/", edit_zone, name="edit_zone"),
    path("<int:zone_id>/archive/", archive_zone, name="archive_zone"),
    path("refresh-weather/", refresh_weather, name="refresh_weather"),
]
