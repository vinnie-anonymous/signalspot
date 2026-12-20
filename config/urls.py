from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Signal Spot moderation"
admin.site.site_title = "Signal Spot admin"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("", include("spots.urls")),
]
