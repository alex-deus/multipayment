from django_prometheus.exports import ExportToDjangoView

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.urls import include, path

from apps.common import views

admin.site.site_header = "MultiPayment - Admin"
admin.site.site_title = "Admin"
admin.site.index_title = "Welcome to MultiPayment"

urlpatterns = [
    path("api/v1/", include(("apps.api.urls", "apps.api"), namespace="api_v1")),
    path("admin/", admin.site.urls),
    path("health/", views.HealthCheckView.as_view(), name="health"),
    path("metrics/", ExportToDjangoView, name="prometheus-django-metrics"),
]

if settings.DEBUG:
    urlpatterns += staticfiles_urlpatterns()
    urlpatterns += static(prefix=settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
