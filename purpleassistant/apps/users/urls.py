from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    path('',views.login_page,name='login_page'),

    #admin url
    path('user_management/',views.user_management,name='user_management'),
]