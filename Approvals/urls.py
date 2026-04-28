from django.urls import path
from . import views

urlpatterns = [
    path("Approve", views.Approve.as_view(), name="approve"),
    path("ApproveData/<str:pk>", views.ApproveDetails.as_view(), name="ApproveData"),
    path(
        "ApprovalAction/<str:pk>", views.ApprovalAction.as_view(), name="ApprovalAction"
    ),
    path("getDocs/<str:pk>/<str:id>/", views.viewDocs, name="getDocs"),
    path(
        "PurchaseApproval/<str:pk>",
        views.PurchaseApproval.as_view(),
        name="PurchaseApproval",
    ),
]
