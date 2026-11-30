from django.urls import path

from activity import views

urlpatterns = [
    path("", views.home, name="activity-home"),
    path("healthz", views.health, name="activity-health"),
]
