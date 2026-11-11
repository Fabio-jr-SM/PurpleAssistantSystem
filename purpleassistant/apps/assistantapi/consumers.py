"""WebSocket bridge for real-time mouth intensity commands.

The browser remains the Gemini Live audio player. This channel carries only
small, normalized control values to the registered ESP32 device.
"""

import asyncio
import hmac
from urllib.parse import parse_qs

from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.conf import settings


def _query(scope, name, default=""):
    values = parse_qs(scope.get("query_string", b"").decode("utf-8"))
    return values.get(name, [default])[0]


def _group_name(device_id):
    safe = "".join(character if character.isalnum() or character in "-_" else "_" for character in device_id)
    return f"mouth_device_{safe[:48]}"


class _DeviceRegistry:
    lock = asyncio.Lock()
    devices = set()
    owners = {}


class Esp32Consumer(AsyncJsonWebsocketConsumer):
    """Endpoint used by the ESP32 to register and receive mouth commands."""

    async def connect(self):
        self.device_id = _query(self.scope, "device", settings.ESP32_MOUTH_DEVICE_ID)
        token = _query(self.scope, "token")
        expected = settings.ESP32_WS_TOKEN
        if not expected or not hmac.compare_digest(token, expected):
            await self.close(code=4403)
            return
        if self.device_id != settings.ESP32_MOUTH_DEVICE_ID:
            await self.close(code=4403)
            return

        self.group_name = _group_name(self.device_id)
        await self.accept()
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        async with _DeviceRegistry.lock:
            _DeviceRegistry.devices.add(self.device_id)
        await self.channel_layer.group_send(
            self.group_name,
            {"type": "device.status", "status": "online", "device_id": self.device_id},
        )
        await self.send_json({"type": "registered", "device_id": self.device_id})

    async def disconnect(self, close_code):
        if not getattr(self, "group_name", None):
            return
        await self.channel_layer.group_discard(self.group_name, self.channel_name)
        async with _DeviceRegistry.lock:
            _DeviceRegistry.devices.discard(self.device_id)
        await self.channel_layer.group_send(
            self.group_name,
            {"type": "device.status", "status": "offline", "device_id": self.device_id},
        )

    async def receive_json(self, content, **kwargs):
        # The device only needs to register once. Unknown payloads are ignored
        # instead of being forwarded to any browser session.
        if content.get("type") == "ping":
            await self.send_json({"type": "pong"})

    async def mouth_command(self, event):
        await self.send_json({"type": "mouth", "value": event["value"]})

    async def device_status(self, event):
        # Status notifications are intended for browser consumers in the same group.
        return


class MouthConsumer(AsyncJsonWebsocketConsumer):
    """Authenticated browser endpoint that relays normalized mouth values."""

    async def connect(self):
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return

        self.device_id = _query(self.scope, "device", settings.ESP32_MOUTH_DEVICE_ID)
        if self.device_id != settings.ESP32_MOUTH_DEVICE_ID:
            await self.close(code=4403)
            return

        self.group_name = _group_name(self.device_id)
        async with _DeviceRegistry.lock:
            current_owner = _DeviceRegistry.owners.get(self.device_id)
            if current_owner is not None and current_owner != user.pk:
                await self.close(code=4409)
                return
            _DeviceRegistry.owners[self.device_id] = user.pk

        await self.accept()
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.send_json({
            "type": "bridge_status",
            "status": "online" if self.device_id in _DeviceRegistry.devices else "device_unavailable",
        })

    async def disconnect(self, close_code):
        if getattr(self, "group_name", None):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)
        async with _DeviceRegistry.lock:
            if _DeviceRegistry.owners.get(getattr(self, "device_id", None)) == self.scope["user"].pk:
                _DeviceRegistry.owners.pop(self.device_id, None)

    async def receive_json(self, content, **kwargs):
        if content.get("type") != "mouth":
            return
        try:
            value = max(0.0, min(1.0, float(content.get("value", 0.0))))
        except (TypeError, ValueError):
            await self.send_json({"type": "bridge_error", "message": "Valor de boca inválido."})
            return

        if self.device_id not in _DeviceRegistry.devices:
            await self.send_json({"type": "bridge_status", "status": "device_unavailable"})
            return

        await self.channel_layer.group_send(
            self.group_name,
            {"type": "mouth.command", "value": round(value, 3)},
        )

    async def mouth_command(self, event):
        # Do not echo control messages to the browser.
        return

    async def device_status(self, event):
        await self.send_json({
            "type": "bridge_status",
            "status": event.get("status", "offline"),
            "device_id": event.get("device_id"),
        })
