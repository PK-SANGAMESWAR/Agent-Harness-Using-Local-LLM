from django.contrib import admin
from django.contrib.staticfiles.views import serve
from django.urls import include, path, re_path

urlpatterns = [
    path("", include("qa_hooks.urls")),
    # QA-Swarm: serve static files with DEBUG off (local test target only).
    re_path(r"^static/(?P<path>.*)$", serve, {"insecure": True}),
    path("", include("realworld.articles.urls")),
    path("", include("realworld.accounts.urls")),
    path("comments/", include("realworld.comments.urls")),
    path("admin/", admin.site.urls),
]
