from django.urls import path

from .views import (
    FileCollectionView,
    FileDetailView,
    FileDownloadView,
    FilePreviewView,
)


app_name = "files"

urlpatterns = [
    path("", FileCollectionView.as_view(), name="file-collection"),
    path("<str:file_id>/", FileDetailView.as_view(), name="file-detail"),
    path(
        "<str:file_id>/download/",
        FileDownloadView.as_view(),
        name="file-download",
    ),
    path(
        "<str:file_id>/preview/",
        FilePreviewView.as_view(),
        name="file-preview",
    ),
]
