from django.urls import path
from . import views

urlpatterns = [
    path("BudgetMemo", views.BudgetMemo.as_view(), name="BudgetMemo"),
    path("BudgetMemo/<str:pk>", views.MemoDetails.as_view(), name="MemoDetails"),
    path("submit/<str:pk>", views.submitMemo.as_view(), name="submitMemo"),
    # path('JobGrade/', views.JobGrade.as_view(), name="JobGrade"),
    # path('JobGradePointer/', views.JobGradePointer.as_view(), name="JobGradePointer"),
]
