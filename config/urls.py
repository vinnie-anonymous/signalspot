from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "SignalSpot moderation"
admin.site.site_title = "SignalSpot admin"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("", include("spots.urls")),
]
