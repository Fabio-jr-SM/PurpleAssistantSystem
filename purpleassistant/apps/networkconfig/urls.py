from django.urls import path
from . import views

app_name = 'networkconfig'

urlpatterns = [
    path('',views.networkconfig,name='networkconfig'),
]