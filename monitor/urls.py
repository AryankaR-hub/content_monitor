from django.urls import path
from . import views

urlpatterns = [
    # Keywords
    path("keywords/", views.list_keywords, name="keyword-list"),
    path("keywords/create/", views.create_keyword, name="keyword-create"),

    # Scan
    path("scan/", views.trigger_scan, name="scan"),

    # Flags
    path("flags/", views.list_flags, name="flag-list"),
    path("flags/<int:pk>/", views.get_flag, name="flag-detail"),
    path("flags/<int:pk>/update/", views.update_flag_status, name="flag-update"),
]
