from django.urls import path

from .views import FileCollectionView


app_name = "files"

urlpatterns = [
    path("", FileCollectionView.as_view(), name="file-collection"),
]
