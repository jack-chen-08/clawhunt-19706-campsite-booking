from django.urls import include, path

urlpatterns = [
    path("api/camp/", include("camp.urls")),
]
