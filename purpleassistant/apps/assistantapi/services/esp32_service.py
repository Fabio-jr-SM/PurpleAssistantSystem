"""Commands sent to the authenticated ESP32 WebSocket group."""

from __future__ import annotations

import wave
from pathlib import Path

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings

from apps.reportscontent.utils import create_log


def device_group_name(device_id: str | None = None) -> str:
    device_id = device_id or settings.ESP32_MOUTH_DEVICE_ID
    safe = "".join(
        character if character.isalnum() or character in "-_" else "_"
        for character in device_id
    )
    return f"mouth_device_{safe[:48]}"


def _audio_duration(audio_path: str | Path) -> float:
    with wave.open(str(audio_path), "rb") as audio:
        return audio.getnframes() / float(audio.getframerate())


def dispatch_audio_to_esp32(audio_id: int | str, audio_file_name: str) -> None:
    """Publish an audio command while retaining HTTP polling as a fallback."""
    audio_path = Path(settings.MEDIA_ROOT) / audio_file_name
    suffix = audio_path.suffix.lower().lstrip(".")
    if suffix not in {"wav", "mp3"}:
        raise ValueError("O ESP32 suporta somente áudio WAV ou MP3.")

    duration = _audio_duration(audio_path) if suffix == "wav" else None
    base_url = settings.ESP32_PUBLIC_BASE_URL.rstrip("/")
    media_url = settings.MEDIA_URL.strip("/")
    public_url = f"{base_url}/{media_url}/{audio_file_name.lstrip('/')}"
    event = {
        "type": "audio.command",
        "id": str(audio_id),
        "url": public_url,
        "format": suffix,
        "duration": duration,
        "mouth_delay_ms": settings.ESP32_MOUTH_DELAY_MS,
    }

    channel_layer = get_channel_layer()
    if channel_layer is None:
        raise RuntimeError("Channel layer do ESP32 não está configurado.")
    async_to_sync(channel_layer.group_send)(device_group_name(), event)
    create_log(
        type="info",
        source="ESP32",
        message="Comando de áudio enviado ao grupo do dispositivo",
        details=f"ID: {audio_id} | Formato: {suffix} | Duração: {duration}",
    )


def dispatch_audio_stop_to_esp32(audio_id: int | str | None = None) -> None:
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    async_to_sync(channel_layer.group_send)(
        device_group_name(),
        {"type": "audio.stop.command", "id": str(audio_id) if audio_id is not None else ""},
    )


def dispatch_volume_to_esp32(value: float) -> None:
    value = max(0.0, min(1.0, float(value)))
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    async_to_sync(channel_layer.group_send)(
        device_group_name(),
        {"type": "volume.command", "value": round(value, 3)},
    )
