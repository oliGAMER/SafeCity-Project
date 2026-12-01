from django.urls import path

from .views import archive_zone, create_zone, edit_zone, heat_map, heat_map_data, refresh_weather, zone_list

app_name = "risk_zones"

urlpatterns = [
    path("", zone_list, name="zone_list"),
    path("new/", create_zone, name="create_zone"),
    path("<int:zone_id>/edit/", edit_zone, name="edit_zone"),
    path("<int:zone_id>/archive/", archive_zone, name="archive_zone"),
    path("map/", heat_map, name="heat_map"),
    path("map/data/", heat_map_data, name="heat_map_data"),
    path("refresh-weather/", refresh_weather, name="refresh_weather"),
]
