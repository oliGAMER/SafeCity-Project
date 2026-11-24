from django.urls import path

from .views import report_emergency, report_received

app_name = "incidents"

urlpatterns = [
    path("report/", report_emergency, name="report_emergency"),
    path("<uuid:public_id>/", report_received, name="report_received"),
]
