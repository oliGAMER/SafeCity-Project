from django.urls import path

from .views import emergency_requests, emergency_requests_data, report_emergency, report_received

app_name = "incidents"

urlpatterns = [
    path("report/", report_emergency, name="report_emergency"),
    path("requests/", emergency_requests, name="emergency_requests"),
    path("requests/data/", emergency_requests_data, name="emergency_requests_data"),
    path("<uuid:public_id>/", report_received, name="report_received"),
]
