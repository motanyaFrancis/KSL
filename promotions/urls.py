from django.urls import path
from . import views

urlpatterns = [
    path('promotions', views.Promotions.as_view(), name="promotions"),
    path('promotionDetails/<str:pk>', views.PromotionDetails.as_view(), name="promotionDetails"),
    path('submitPromotion/', views.submitPromotion.as_view(), name="submitPromotion"),
    path('JobGrade/', views.JobGrade.as_view(), name="JobGrade"),
    path('JobGradePointer/', views.JobGradePointer.as_view(), name="JobGradePointer"),
]