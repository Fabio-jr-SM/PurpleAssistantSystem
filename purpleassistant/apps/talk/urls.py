from django.urls import path
from . import views

app_name = 'talk'

urlpatterns = [
	path("", views.talk, name="talk"),
]
