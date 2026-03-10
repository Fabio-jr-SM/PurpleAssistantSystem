from django.urls import path
from . import views

app_name = 'networkconfig'

urlpatterns = [
    path('', views.networkconfig, name='networkconfig'),
    path("status/update/", views.update_status, name="update_status"),
    path("status/get/", views.get_status, name="get_status"),
    path("status/api/", views.device_status_api, name="device_status_api"),

]
