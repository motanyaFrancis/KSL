from django.urls import path
from . import views

urlpatterns = [
    path('acting', views.Acting.as_view(), name="acting"),
    path('ActingDetails/<str:pk>',views.ActingDetails.as_view(),name='ActingDetails'),
    path('submitActing', views.submitActing.as_view(), name="submitActing"),
]