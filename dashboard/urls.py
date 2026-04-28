from django.urls import path
from django.urls import path
from django.urls import include
from . import views

from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("dashboard", views.Dashboard.as_view(), name="dashboard"),
    path(
        "Leave_Notification",
        views.Leave_Notification.as_view(),
        name="Leave_Notification",
    ),
    path("Manual", views.Manual.as_view(), name="Manual"),
    path("LeaveBalance/", views.LeaveBalance.as_view(), name="LeaveBalance"),
    path("Feedback/", views.Feedback.as_view(), name="Feedback"),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
