from django.urls import path
from . import views

app_name = 'networkconfig'

urlpatterns = [
    path('', views.networkconfig, name='networkconfig'),
    path("save/", views.save_wifi, name="save_wifi"),
    path("get/", views.get_wifi, name="get_wifi"),
    path("clear/", views.clear_wifi, name="clear_wifi"),
    path("status/update/", views.update_status, name="update_status"),
    path("status/get/", views.get_status, name="get_status"),
]
