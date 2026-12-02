from django.urls import path

from .views import (
    accept_request,
    decline_request,
    emergency_requests,
    emergency_requests_data,
    report_emergency,
    report_received,
    report_status_data,
    resolve_request,
    try_again,
)

app_name = "incidents"

urlpatterns = [
    path("report/", report_emergency, name="report_emergency"),
    path("requests/", emergency_requests, name="emergency_requests"),
    path("requests/data/", emergency_requests_data, name="emergency_requests_data"),
    path("requests/<int:ping_id>/accept/", accept_request, name="accept_request"),
    path("requests/<int:ping_id>/decline/", decline_request, name="decline_request"),
    path("requests/<int:ping_id>/resolve/", resolve_request, name="resolve_request"),
    path("<uuid:public_id>/", report_received, name="report_received"),
    path("<uuid:public_id>/status/", report_status_data, name="report_status_data"),
    path("<uuid:public_id>/try-again/", try_again, name="try_again"),
]
