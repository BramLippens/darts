from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Darts admin"
admin.site.site_title = "Darts admin"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("accounts.urls")),
    path("", include("matches.urls")),
]
