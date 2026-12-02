from django.urls import path

from .views import archive_zone, create_zone, edit_zone, heat_map, heat_map_data, refresh_weather, respond_to_check_in, response_rates, severity_history, severity_history_export, worker_alert, zone_list

app_name = "risk_zones"

urlpatterns = [
    path("", zone_list, name="zone_list"),
    path("new/", create_zone, name="create_zone"),
    path("<int:zone_id>/edit/", edit_zone, name="edit_zone"),
    path("<int:zone_id>/archive/", archive_zone, name="archive_zone"),
    path("map/", heat_map, name="heat_map"),
    path("map/data/", heat_map_data, name="heat_map_data"),
    path("alerts/check/", worker_alert, name="worker_alert"),
    path("alerts/check-in/<int:check_in_id>/", respond_to_check_in, name="check_in_respond"),
    path("alerts/response-rates/", response_rates, name="response_rates"),
    path("history/", severity_history, name="severity_history"),
    path("history/export/", severity_history_export, name="severity_history_export"),
    path("refresh-weather/", refresh_weather, name="refresh_weather"),
]
