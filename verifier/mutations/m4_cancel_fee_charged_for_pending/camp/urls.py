from django.urls import path, re_path

from . import views

urlpatterns = [
    path("campsites/", views.campsite_list, name="campsite-list"),
    path("campsites/<str:code>/", views.campsite_detail, name="campsite-detail"),
    path("bookings/", views.booking_collection, name="booking-collection"),
    path("bookings/<str:booking_no>/", views.booking_detail, name="booking-detail"),
    re_path(
        r"^bookings/(?P<booking_no>[-\w]+)/(?P<action>confirm|checkin|checkout|cancel)/$",
        views.booking_action,
        name="booking-action",
    ),
    path("summary/", views.summary, name="camp-summary"),
]
