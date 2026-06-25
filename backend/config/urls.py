from django.contrib import admin
from django.urls import include, path

from health.views import health_check


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/files/", include("files.urls")),
    path("api/health/", health_check, name="health-check"),
]
