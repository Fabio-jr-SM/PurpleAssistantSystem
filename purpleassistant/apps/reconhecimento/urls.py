# apps/reconhecimento/urls.py
from django.urls import path
from . import views

app_name = 'reconhecimento'

urlpatterns = [
    path('real-time-face/', views.iniciar_robo, name='iniciar_robo'),
    path('verificar/', views.verificar_identidade, name='verificar'),
    path('login-facial/', views.login_facial, name='login_facial'),
]
