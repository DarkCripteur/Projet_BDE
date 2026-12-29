from django.urls import path

from . import views

app_name = "elections"

urlpatterns = [
    path("", views.ElectionListView.as_view(), name="liste"),
    path("creer/", views.ElectionCreateView.as_view(), name="creer"),
    path("importer/<int:pk>/", views.ImportEtudiantsView.as_view(), name="importer"),
    
]
