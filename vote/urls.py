"""Adresses qui commencent par /vote/."""

from django.urls import path

from . import views

app_name = "vote"

urlpatterns = [
    path("", views.voter, name="voter"),
    path("confirmation/", views.confirmation, name="confirmation"),
]
