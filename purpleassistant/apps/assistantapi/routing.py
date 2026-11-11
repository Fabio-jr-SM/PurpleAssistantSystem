from django.urls import re_path

from .consumers import Esp32Consumer, MouthConsumer


websocket_urlpatterns = [
    re_path(r"ws/esp32/$", Esp32Consumer.as_asgi()),
    re_path(r"ws/live/mouth/$", MouthConsumer.as_asgi()),
]
