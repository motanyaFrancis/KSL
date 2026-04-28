from django.urls import path
from . import views

urlpatterns = [
    path("targets/", views.EmployeeTargets.as_view(), name="EmployeeTargets"),
    path("appraisals/", views.Appraisals.as_view(), name="Appraisals"),
    path(
        "appraisal/<str:pk>/",
        views.AppraisalDetails.as_view(),
        name="AppraisalDetails",
    ),
    path(
        "FnInitiateEmployeeAppraisal/<str:pk>/",
        views.FnInitiateEmployeeAppraisal.as_view(),
        name="FnInitiateEmployeeAppraisal",
    ),
    path(
        "FnAppraisalScores/<str:pk>/",
        views.FnAppraisalScores.as_view(),
        name="FnAppraisalScores",
    ),
    path(
        "FnSubmitAppraisal/<str:pk>/",
        views.FnSubmitAppraisal.as_view(),
        name="FnSubmitAppraisal",
    ),
    path(
        "FnRecommendedTrainings/<str:pk>/",
        views.FnRecommendedTrainings.as_view(),
        name="FnRecommendedTrainings",
    ),
    path(
        "FnAppraiseeComments/<str:pk>/",
        views.FnAppraiseeComments.as_view(),
        name="FnAppraiseeComments",
    ),
    path(
        "FnSupervisor1Comments/<str:pk>/",
        views.FnSupervisor1Comments.as_view(),
        name="FnSupervisor1Comments",
    ),
    path(
        "FnSupervisor2Comments/<str:pk>/",
        views.FnSupervisor2Comments.as_view(),
        name="FnSupervisor2Comments",
    ),
]
