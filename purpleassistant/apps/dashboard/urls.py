from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('',views.dashboard,name='dashboard'),
    path('chat/', views.chat_page, name='chat_page'),
]