from django.urls import path
from . import views

urlpatterns = [
    path('transfer', views.Transfers.as_view(), name="transfer"),
    path('transferDetails/<str:pk>/', views.TransferDetails.as_view(), name="transferDetails"),
    path('submitTransfer/', views.SubmitTransfer.as_view(), name="submitTransfer"),
]