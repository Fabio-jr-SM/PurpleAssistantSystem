from django.urls import path
from . import views

app_name = 'reportscontent'

urlpatterns = [
    path('',views.reportscontent,name='reportscontent'),
]