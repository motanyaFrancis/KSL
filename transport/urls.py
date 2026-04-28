from django.urls import path
from . import views

urlpatterns = [
    path("Transport", views.Transport.as_view(), name="Transport"),
    path(
        "Transport/<str:pk>", views.TransportDetails.as_view(), name="TransportDetails"
    ),
    path(
        "SubmitTransport/<str:pk>",
        views.SubmitTransport.as_view(),
        name="SubmitTransport",
    ),
]
