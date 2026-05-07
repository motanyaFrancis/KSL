"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path('', include("dashboard.urls")),
    path('', include("accounts.urls")),
]

# path("selfservice/", include("HR.urls")),
# path("selfservice/", include("Finance.urls")),
# path("selfservice/", include("Procurement.urls")),
# path("selfservice/", include("Approvals.urls")),
# path("selfservice/", include("advance.urls")),
# path("selfservice/", include("resignation.urls")),
# path("selfservice/", include("transfers.urls")),
# path("selfservice/", include("promotions.urls")),
# path("selfservice/", include("pension.urls")),
# path("selfservice/", include("acting.urls")),
# path("selfservice/", include("reports.urls")),
# path("selfservice/", include("transport.urls")),
# path("selfservice/", include("budget.urls")),
# path("selfservice/", include("appraisal.urls")),
# path("selfservice/", include("sales.urls")),
