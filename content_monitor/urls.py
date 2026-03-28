from django.contrib import admin
from django.urls import path, include
from monitor.views import home

urlpatterns = [
    path("", home, name="home"),
    path("admin/", admin.site.urls),
    path("api/", include("monitor.urls")),
]