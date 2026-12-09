"""Synchronous audio pipeline used by the ESP32 WebSocket consumer."""

from __future__ import annotations

import io
import wave
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.assistantapi.models import ESP32Audio
from apps.assistantapi.services.chat_service import ask_chatgpt
from apps.assistantapi.services.transcription_service import transcribe_audio
from apps.assistantapi.services.tts_service import generate_audio
from apps.history.models import InteractionHistory


def _pcm_to_wav(pcm: bytes, sample_rate: int, channels: int, sample_width: int) -> bytes:
    output = io.BytesIO()
    with wave.open(output, "wb") as wav_file:
        wav_file.setnchannels(channels)
        wav_file.setsampwidth(sample_width)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(pcm)
    return output.getvalue()


def process_audio_capture(
    pcm: bytes,
    *,
    device_id: str,
    sample_rate: int,
    channels: int,
    sample_width: int,
) -> dict[str, str | Path]:
    """Run the existing STT -> chat -> TTS pipeline for one device turn."""
    max_bytes = int(getattr(settings, "ESP32_MAX_CAPTURE_BYTES", 1_000_000))
    if not pcm or len(pcm) > max_bytes:
        raise ValueError("O áudio do ESP32 está vazio ou excede o limite permitido.")
    if sample_rate != 16000 or channels != 1 or sample_width != 2:
        raise ValueError("O protocolo exige PCM mono 16-bit em 16 kHz na entrada.")

    wav_bytes = _pcm_to_wav(pcm, sample_rate, channels, sample_width)
    upload = SimpleUploadedFile(
        "esp32_capture.wav",
        wav_bytes,
        content_type="audio/wav",
    )
    question = transcribe_audio(upload)
    answer = ask_chatgpt(question)
    audio_path = generate_audio(answer)
    if not audio_path:
        raise RuntimeError("O serviço TTS não gerou áudio para o ESP32.")

    relative_path = str(audio_path).replace("media/", "", 1)
    audio_record = ESP32Audio.objects.create(
        text=answer,
        audio_file=relative_path,
        delivered=True,
        delivered_at=timezone.now(),
    )
    InteractionHistory.objects.create(
        question=question,
        response=answer,
        status="success",
        input_type="audio",
        device=device_id,
        category="Geral",
    )
    return {
        "question": question,
        "answer": answer,
        "audio_path": Path(settings.MEDIA_ROOT) / audio_record.audio_file.name,
    }
