from django.urls import path
from .views import ask_view, generate_view, esp32_latest_audio

app_name = "assistantapi"

urlpatterns = [
    path("ask/", ask_view, name="ask"),
    path("generate/", generate_view, name="generate"),
    path("esp32/latest-audio/", esp32_latest_audio, name="esp32_latest_audio"),
]
