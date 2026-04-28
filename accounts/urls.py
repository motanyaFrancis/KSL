from django.urls import path,include
from . import views

urlpatterns = [
    path('', views.Login.as_view(), name='auth'),
    path('logout', views.logout, name='logout'),
    path('profile', views.profile.as_view(), name='profile'),
    path('Update_profile_picture', views.Update_profile_picture.as_view(), name='Update_profile_picture'),
    path('ForgotPortalPassword/', views.FnForgotPortalPassword.as_view(), name='ForgotPortalPassword'),
    path('ChangePortalPassword/', views.FnChangePortalPassword.as_view(), name='ChangePortalPassword'),
    path('reset/', views.ResetPassword.as_view(), name='reset'),
]
