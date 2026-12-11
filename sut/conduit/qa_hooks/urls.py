from django.urls import path

from . import views

urlpatterns = [
    path("health", views.health, name="sut_health"),
    path("__sut/reset", views.sut_reset, name="sut_reset"),
]
