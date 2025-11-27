from django.urls import include, path

urlpatterns = [
    path("callback/", include(("apps.api.callback.urls", "apps.api"), namespace="callback")),
    path("docs/", include(("apps.api.docs.urls", "apps.api"), namespace="docs")),
    path("merchant/", include(("apps.api.merchant.urls", "apps.api"), namespace="merchant")),
]
