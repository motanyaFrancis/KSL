from django.urls import path
from . import views

urlpatterns = [
    path("LeaveReport", views.LeaveReport.as_view(), name="LeaveReport"),
]
