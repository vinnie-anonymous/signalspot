from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("spots/", views.spot_list, name="spot_list"),
    path("spots/map/", views.map_view, name="map"),
    path("spots/add/", views.add_spot, name="add_spot"),
    path("spots/<int:pk>/", views.spot_detail, name="spot_detail"),
    path("spots/<int:pk>/verify/", views.toggle_verified, name="toggle_verified"),
    path("spots/<int:pk>/outdated/", views.flag_outdated, name="flag_outdated"),
    path("spots/<int:pk>/report/", views.add_report, name="add_report"),
    path("api/spots/", views.spots_api, name="spots_api"),
]
