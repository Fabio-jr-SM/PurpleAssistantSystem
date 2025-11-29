import requests
from django.utils import timezone
from apps.reportscontent.utils import create_log
from apps.assistantapi.models import ESP32Audio

ESP32_URL = "http://192.168.1.11/audio"

def notify_esp32(audio_url: str, text: str):
    True