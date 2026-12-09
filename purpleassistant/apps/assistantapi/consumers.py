"""WebSocket consumers for the ESP32 and the browser mouth bridge."""

import asyncio
import hmac
import json
import math
import wave
from urllib.parse import parse_qs

from asgiref.sync import sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.conf import settings
from django.utils import timezone

from apps.networkconfig.models import DeviceStatus
from apps.reportscontent.utils import create_log
from .services.esp32_realtime_service import process_audio_capture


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
    """Authenticated, persistent audio/control channel for one ESP32."""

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
        self.capture = None
        self.processing_task = None
        self.disconnected = False
        self.audio_commands = {}
        self.mouth_task = None
        self.mouth_fallback_task = None
        await self.accept()
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        async with _DeviceRegistry.lock:
            _DeviceRegistry.devices.add(self.device_id)
        await self.channel_layer.group_send(
            self.group_name,
            {"type": "device.status", "status": "online", "device_id": self.device_id},
        )
        await self.send_json({
            "type": "registered",
            "device_id": self.device_id,
            "protocol_version": 1,
            "input": {"format": "pcm_s16le", "sample_rate": 16000, "channels": 1},
            "output": {"format": "pcm_s16le", "sample_rate": 24000, "channels": 1},
        })

    async def disconnect(self, close_code):
        self.disconnected = True
        if self.processing_task and not self.processing_task.done():
            self.processing_task.cancel()
        for task in (self.mouth_task, self.mouth_fallback_task):
            if task and not task.done():
                task.cancel()
        if not getattr(self, "group_name", None):
            return
        await self.channel_layer.group_discard(self.group_name, self.channel_name)
        async with _DeviceRegistry.lock:
            _DeviceRegistry.devices.discard(self.device_id)
        await self.channel_layer.group_send(
            self.group_name,
            {"type": "device.status", "status": "offline", "device_id": self.device_id},
        )

    async def receive(self, text_data=None, bytes_data=None, **kwargs):
        if bytes_data is not None:
            await self._receive_audio(bytes_data)
            return
        if text_data:
            try:
                content = json.loads(text_data)
            except json.JSONDecodeError:
                await self._send_json({"type": "error", "code": "invalid_json"})
                return
            await self._receive_control(content)

    async def _send_json(self, content):
        if not self.disconnected:
            await self.send_json(content)

    async def _receive_control(self, content):
        message_type = content.get("type")
        if message_type == "ping":
            await self._send_json({"type": "pong"})
            return
        if message_type == "device_connected":
            await self._send_json({"type": "ready", "device_id": self.device_id})
            return
        if message_type == "audio_status":
            await self._handle_audio_status(content)
            return
        if message_type == "audio_start":
            if self.capture is not None or (self.processing_task and not self.processing_task.done()):
                await self._send_json({"type": "error", "code": "busy"})
                return
            try:
                sample_rate = int(content.get("sample_rate", 0))
                channels = int(content.get("channels", 0))
            except (TypeError, ValueError):
                sample_rate = channels = 0
            if content.get("format") != "pcm_s16le" or sample_rate != 16000 or channels != 1:
                await self._send_json({"type": "error", "code": "unsupported_audio_format"})
                return
            self.capture = {
                "session_id": str(content.get("session_id", ""))[:64],
                "sample_rate": 16000,
                "channels": 1,
                "sample_width": 2,
                "data": bytearray(),
            }
            await self._send_json({"type": "capture_started", "session_id": self.capture["session_id"]})
            return
        if message_type == "audio_end":
            if self.capture is None:
                await self._send_json({"type": "error", "code": "no_capture"})
                return
            capture = self.capture
            self.capture = None
            await self._send_json({"type": "processing", "status": "transcribing", "session_id": capture["session_id"]})
            self.processing_task = asyncio.create_task(self._process_capture(capture))

    async def _receive_audio(self, data):
        if self.capture is None:
            await self._send_json({"type": "error", "code": "audio_not_started"})
            return
        chunk_limit = int(getattr(settings, "ESP32_AUDIO_CHUNK_BYTES", 8192))
        if not data or len(data) > chunk_limit:
            await self._send_json({"type": "error", "code": "invalid_audio_chunk"})
            return
        capture = self.capture
        capture["data"].extend(data)
        if len(capture["data"]) > int(getattr(settings, "ESP32_MAX_CAPTURE_BYTES", 1_000_000)):
            self.capture = None
            await self._send_json({"type": "error", "code": "audio_too_large"})

    async def _handle_audio_status(self, content):
        status = str(content.get("status", "")).lower()
        audio_id = str(content.get("id", ""))[:100]
        if status not in {"playing", "finished", "error", "stopped"}:
            return

        await sync_to_async(DeviceStatus.objects.update_or_create)(
            id=1,
            defaults={
                "status": "playing" if status == "playing" else "online",
                "last_seen": timezone.now(),
            },
        )
        await sync_to_async(create_log)(
            type="error" if status == "error" else "info",
            source="ESP32",
            message="Status de áudio recebido",
            details=f"ID: {audio_id} | Status: {status}",
        )

        if status == "playing":
            fallback = self.mouth_fallback_task
            if fallback and not fallback.done():
                fallback.cancel()
            duration = self.audio_commands.get(audio_id, {}).get("duration")
            if duration:
                await self._start_mouth_animation(audio_id, float(duration))
        else:
            await self._stop_mouth_animation()

    async def _process_capture(self, capture):
        try:
            result = await asyncio.to_thread(
                process_audio_capture,
                bytes(capture["data"]),
                device_id=self.device_id,
                sample_rate=capture["sample_rate"],
                channels=capture["channels"],
                sample_width=capture["sample_width"],
            )
            await self._send_json({
                "type": "response_text",
                "session_id": capture["session_id"],
                "text": result["answer"],
            })
            await self._stream_wav(result["audio_path"], capture["session_id"])
        except asyncio.CancelledError:
            raise
        except Exception as error:
            await self._send_json({"type": "error", "code": "processing_failed", "message": str(error)[:300]})

    async def _stream_wav(self, audio_path, session_id):
        chunk_size = int(getattr(settings, "ESP32_AUDIO_CHUNK_BYTES", 8192))
        with wave.open(str(audio_path), "rb") as audio:
            if audio.getnchannels() != 1 or audio.getsampwidth() != 2 or audio.getframerate() != 24000:
                raise ValueError("O áudio TTS não está em PCM mono 16-bit/24 kHz.")
            await self._send_json({
                "type": "playback_start",
                "session_id": session_id,
                "format": "pcm_s16le",
                "sample_rate": 24000,
                "channels": 1,
            })
            while True:
                chunk = audio.readframes(chunk_size // 2)
                if not chunk:
                    break
                if self.disconnected:
                    return
                await self.send(bytes_data=chunk)
                await asyncio.sleep(len(chunk) / (24000 * 2))
            await self._send_json({"type": "playback_end", "session_id": session_id})

    async def audio_command(self, event):
        audio_id = str(event.get("id", ""))[:100]
        duration = event.get("duration")
        try:
            duration = float(duration) if duration is not None else None
        except (TypeError, ValueError):
            duration = None
        self.audio_commands[audio_id] = {"duration": duration}
        await self._stop_mouth_animation()
        await self._send_json({
            "type": "audio",
            "id": audio_id,
            "url": event["url"],
            "format": event.get("format", "mp3"),
        })
        if duration:
            self.mouth_fallback_task = asyncio.create_task(
                self._delayed_mouth_start(
                    audio_id,
                    duration,
                    int(event.get("mouth_delay_ms", settings.ESP32_MOUTH_DELAY_MS)),
                )
            )

    async def _delayed_mouth_start(self, audio_id, duration, delay_ms):
        try:
            await asyncio.sleep(max(0, delay_ms) / 1000)
            if not self.disconnected:
                await self._start_mouth_animation(audio_id, duration)
        except asyncio.CancelledError:
            return

    async def _start_mouth_animation(self, audio_id, duration):
        await self._stop_mouth_animation()
        self.mouth_task = asyncio.create_task(self._mouth_animation(audio_id, duration))

    async def _mouth_animation(self, audio_id, duration):
        started = asyncio.get_running_loop().time()
        try:
            while asyncio.get_running_loop().time() - started < duration:
                elapsed = asyncio.get_running_loop().time() - started
                value = 0.2 + 0.7 * abs(math.sin(elapsed * 8.0))
                await self.send_json({"type": "mouth", "value": round(value, 3)})
                await asyncio.sleep(0.08)
        except asyncio.CancelledError:
            raise
        finally:
            if not self.disconnected:
                await self.send_json({"type": "mouth", "value": 0.0})

    async def _stop_mouth_animation(self):
        current = asyncio.current_task()
        for attribute in ("mouth_task", "mouth_fallback_task"):
            task = getattr(self, attribute, None)
            if task and task is not current and not task.done():
                task.cancel()
            setattr(self, attribute, None)

    async def audio_stop_command(self, event):
        await self._stop_mouth_animation()
        await self._send_json({"type": "audio_stop"})

    async def volume_command(self, event):
        await self._send_json({"type": "volume", "value": event["value"]})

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

    async def audio_command(self, event):
        return

    async def audio_stop_command(self, event):
        return

    async def volume_command(self, event):
        return
