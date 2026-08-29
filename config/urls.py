from django.contrib import admin
from django.conf import settings
from django.urls import include, path, re_path
from django.views.static import serve


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("accounts.urls")),
    path("students/", include("students.urls")),
    path("fees/", include("fees.urls")),
    path("results/", include("results.urls")),
    path("teachers/", include("teachers.urls")),
    path("attendance/", include("attendance.urls")),
    re_path(
        r"^media/(?P<path>.*)$",
        serve,
        {"document_root": settings.MEDIA_ROOT},
    ),
]

admin.site.site_header = "Smart Campus Administration"
admin.site.site_title = "Smart Campus Admin"
admin.site.index_title = "Welcome to Smart Campus Admin Portal"
admin.site.site_url = "/"
