from django.urls import path
from . import views


urlpatterns = [
    path("pension", views.Pension.as_view(), name="pension"),
]
