from django.urls import path

from . import views

urlpatterns = [
    path("leave", views.Leave_Request.as_view(), name="leave"),
    path("Leave_Data", views.Leave_Data.as_view(), name="Leave_Data"),
    path(
        "LeaveAttachments/<str:pk>/",
        views.LeaveAttachments.as_view(),
        name="LeaveAttachments",
    ),
    path(
        "LeaveApproversData/<str:pk>/",
        views.Leave_Approvers_Data.as_view(),
        name="Leave_Approvers_Data",
    ),
    path("leave/detail/<str:pk>", views.LeaveDetail.as_view(), name="LeaveDetail"),
    path("LeaveApprove/<str:pk>", views.LeaveApproval.as_view(), name="LeaveApprove"),
    path(
        "LeaveApprovalRequest/",
        views.LeaveApprovalRequest.as_view(),
        name="LeaveApprovalRequest",
    ),
    path(
        "RemoveAttachment/", views.RemoveAttachment.as_view(), name="RemoveAttachment"
    ),
    path(
        "CancelApprovalForm/",
        views.CancelApprovalForm.as_view(),
        name="CancelApprovalForm",
    ),
    path(
        "LeaveCancel/<str:pk>", views.LeaveCancelApproval.as_view(), name="LeaveCancel"
    ),
    path(
        "FnGenerateLeave/<str:pk>",
        views.FnGenerateLeaveReport.as_view(),
        name="FnGenerateLeaveReport",
    ),
    path(
        "DeleteLeaveAttachment/<str:pk>",
        views.DeleteLeaveAttachment.as_view(),
        name="DeleteLeaveAttachment",
    ),
    path("FnLeaveBalances", views.FnLeaveBalances.as_view(), name="FnLeaveBalances"),
    path("training", views.Training_Request.as_view(), name="training_request"),
    path("Training_Data", views.Training_Data.as_view(), name="Training_Data"),
    path("Destinations/", views.Destinations.as_view(), name="Destinations"),
    path(
        "TrainingApprovalRequest/",
        views.TrainingApprovalRequest.as_view(),
        name="TrainingApprovalRequest",
    ),
    path(
        "CancelTrainingApproval/",
        views.CancelTrainingApproval.as_view(),
        name="CancelTrainingApproval",
    ),
    path(
        "training/detail/<str:pk>",
        views.TrainingDetail.as_view(),
        name="TrainingDetail",
    ),
    path(
        "TrainingLines/<str:pk>/", views.TrainingLines.as_view(), name="TrainingLines"
    ),
    path(
        "RemoveTrainingLine/<str:pk>/",
        views.RemoveTrainingLine.as_view(),
        name="RemoveTrainingLine",
    ),
    path(
        "TrainApprove/<str:pk>", views.TrainingApproval.as_view(), name="TrainApprove"
    ),
    path(
        "TrainCancel/<str:pk>",
        views.TrainingCancelApproval.as_view(),
        name="TrainCancel",
    ),
    path(
        "FnGenerateTraining/<str:pk>",
        views.FnGenerateTrainingReport.as_view(),
        name="FnGenerateTrainingReport",
    ),
    path("Attachments/<str:pk>/", views.Attachments.as_view(), name="Attachments"),
    path(
        "UploadTrainingAttachment/<str:pk>",
        views.UploadTrainingAttachment.as_view(),
        name="UploadTrainingAttachment",
    ),
    path(
        "FnAdhocLineDelete/<str:pk>",
        views.FnAdhocLineDelete.as_view(),
        name="FnAdhocLineDelete",
    ),
    path("PayrollDocuments", views.PayrollDocuments.as_view(), name="PayrollDocuments"),
    path("disciplinary", views.Disciplinary.as_view(), name="disciplinary"),
    path(
        "DisciplineDetails/<str:pk>",
        views.DisciplineDetail.as_view(),
        name="DisciplineDetail",
    ),
    path(
        "DisciplineResponse/<str:pk>",
        views.DisciplinaryResponse.as_view(),
        name="DisciplineResponse",
    ),
    path(
        "UploadDisciplinaryAttachment/<str:pk>",
        views.UploadDisciplinaryAttachment.as_view(),
        name="UploadDisciplinaryAttachment",
    ),
    path(
        "ApproversData/<str:pk>/", views.ApproversData.as_view(), name="ApproversData"
    ),
    path(
        "FnGetOldSystemPayslip/",
        views.FnGetOldSystemPayslip.as_view(),
        name="FnGetOldSystemPayslip",
    ),
    path(
        "FnGetOldSystemP9/",
        views.FnGetOldSystemP9.as_view(),
        name="FnGetOldSystemP9",
    ),
    path(
        "get_director/",
        views.get_director.as_view(),
        name="get_director",
    ),
    path("OfficialTrips/", views.OfficialTrips.as_view(), name="OfficialTrips"),
    path("OfficialTripsDetail/<str:pk>", views.OfficialTripsDetail.as_view(), name="OfficialTripsDetail"),
    path("officialTripAttachments/<str:pk>", views.officialTripAttachments.as_view(), name="officialTripAttachments"),
    path("officialTripApproval/<str:pk>", views.officialTripApproval.as_view(), name="officialTripApproval"),
]
