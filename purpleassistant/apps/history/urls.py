from django.urls import path
from . import views

app_name = 'history'

urlpatterns = [
    path('',views.history,name='history'),
    path('api/',views.history_api,name='histoy_api')
]
