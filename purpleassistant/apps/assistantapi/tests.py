from pathlib import Path
import tempfile
import wave
from types import SimpleNamespace
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.test import SimpleTestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from channels.layers import get_channel_layer

from purpleassistant.asgi import application

from .services.transcription_service import transcribe_audio


class TranscriptionPersistenceTests(TestCase):
    @patch("apps.assistantapi.views.transcribe_audio")
    def test_transcription_without_speech_returns_actionable_status(self, transcribe):
        transcribe.side_effect = ValueError(
            "Não foi possível identificar uma fala clara. Tente gravar novamente."
        )
        client = APIClient()
        audio = SimpleUploadedFile(
            "gravacao.webm",
            b"audio-data",
            content_type="audio/webm",
        )

        response = client.post(
            "/assistantapi/transcribe/",
            {"audio": audio},
            format="multipart",
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.data["code"], "speech_not_detected")

    @patch("apps.assistantapi.services.transcription_service._convert_to_wav")
    @patch("apps.assistantapi.services.transcription_service.get_transcription_model")
    def test_uploaded_webm_is_converted_to_wav_inside_media(self, get_model, convert_to_wav):
        class FakeModel:
            def transcribe(self, path, **kwargs):
                self.path = path
                return iter([SimpleNamespace(text=" teste ")]), SimpleNamespace(language="pt")

        fake_model = FakeModel()
        get_model.return_value = fake_model

        def fake_conversion(source_path, destination_path):
            destination_path.write_bytes(b"fake-wav-content")

        convert_to_wav.side_effect = fake_conversion
        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                audio = SimpleUploadedFile(
                    "gravacao.webm",
                    b"fake-webm-content",
                    content_type="audio/webm",
                )

                self.assertEqual(transcribe_audio(audio), "teste")
                saved_path = Path(media_root) / "gravacao.wav"
                self.assertTrue(saved_path.exists())
                self.assertEqual(saved_path.read_bytes(), b"fake-wav-content")
                self.assertFalse((Path(media_root) / "gravacao.webm").exists())


class LiveInteractionPersistenceTests(TestCase):
    def test_live_endpoints_require_authentication(self):
        client = APIClient()
        self.assertEqual(client.post("/assistantapi/live/token/").status_code, 403)
        self.assertEqual(client.post("/assistantapi/live/event/").status_code, 403)
        self.assertEqual(
            client.post(
                "/assistantapi/live/interaction/",
                {"question": "teste", "response": "teste"},
                format="json",
            ).status_code,
            403,
        )

    def test_live_event_is_written_to_system_logs(self):
        user = get_user_model().objects.create_user(
            username="event-user",
            password="test-password",
        )
        client = APIClient()
        client.force_authenticate(user=user)

        response = client.post(
            "/assistantapi/live/event/",
            {
                "event": "WebSocket fechado",
                "level": "warning",
                "phase": "websocket",
                "details": "Código 1006; access_token=nao-deve-ser-enviado",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        from apps.reportscontent.models import SystemLog

        log = SystemLog.objects.get(source="Gemini Live")
        self.assertEqual(log.type, "warning")
        self.assertIn("WebSocket fechado", log.message)
        self.assertNotIn("nao-deve-ser-enviado", log.details)

    @patch("apps.assistantapi.views.create_live_ephemeral_token", return_value="ephemeral-token")
    def test_live_token_requires_authenticated_user(self, create_token):
        user = get_user_model().objects.create_user(
            username="token-user",
            password="test-password",
        )
        client = APIClient()
        client.force_authenticate(user=user)

        response = client.post("/assistantapi/live/token/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["token"], "ephemeral-token")
        create_token.assert_called_once_with()

    def test_completed_live_turn_uses_shared_history(self):
        user = get_user_model().objects.create_user(
            username="live-user",
            password="test-password",
        )
        client = APIClient()
        client.force_authenticate(user=user)

        response = client.post(
            "/assistantapi/live/interaction/",
            {
                "question": "Quais são os próximos passos?",
                "response": "Vamos revisar os indicadores.",
                "duration": 4.2,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        history = user.history.get()
        self.assertEqual(history.input_type, "audio")
        self.assertEqual(history.question, "Quais são os próximos passos?")
        self.assertEqual(history.response, "Vamos revisar os indicadores.")
        self.assertEqual(history.duration, 4.2)


class MouthBridgeWebSocketTests(SimpleTestCase):
    def test_esp32_must_present_the_device_token(self):
        async def exercise():
            with override_settings(ESP32_WS_TOKEN="test-token"):
                rejected = WebsocketCommunicator(
                    application,
                    "/ws/esp32/?device=purple-esp32&token=wrong-token",
                )
                connected, _ = await rejected.connect()
                self.assertFalse(connected)

                accepted = WebsocketCommunicator(
                    application,
                    "/ws/esp32/?device=purple-esp32&token=test-token",
                )
                connected, _ = await accepted.connect()
                self.assertTrue(connected)
                registration = await accepted.receive_json_from()
                self.assertEqual(registration["type"], "registered")
                await accepted.disconnect()

        async_to_sync(exercise)()

    def test_audio_protocol_accepts_control_and_binary_frames(self):
        async def exercise():
            with override_settings(ESP32_WS_TOKEN="test-token", ESP32_AUDIO_CHUNK_BYTES=16):
                communicator = WebsocketCommunicator(
                    application,
                    "/ws/esp32/?device=purple-esp32&token=test-token",
                )
                connected, _ = await communicator.connect()
                self.assertTrue(connected)
                await communicator.receive_json_from()

                await communicator.send_json_to({
                    "type": "audio_start",
                    "session_id": "test-session",
                    "format": "pcm_s16le",
                    "sample_rate": 16000,
                    "channels": 1,
                })
                started = await communicator.receive_json_from()
                self.assertEqual(started["type"], "capture_started")
                await communicator.send_to(bytes_data=b"\x00\x00\x01\x00")
                await communicator.send_json_to({"type": "audio_end", "session_id": "test-session"})
                processing = await communicator.receive_json_from()
                self.assertEqual(processing["type"], "processing")
                await communicator.disconnect()

        async_to_sync(exercise)()

    def test_audio_protocol_rejects_binary_frame_without_capture(self):
        async def exercise():
            with override_settings(ESP32_WS_TOKEN="test-token"):
                communicator = WebsocketCommunicator(
                    application,
                    "/ws/esp32/?device=purple-esp32&token=test-token",
                )
                connected, _ = await communicator.connect()
                self.assertTrue(connected)
                await communicator.receive_json_from()
                await communicator.send_to(bytes_data=b"\x00\x00")
                error = await communicator.receive_json_from()
                self.assertEqual(error, {"type": "error", "code": "audio_not_started"})
                await communicator.disconnect()

        async_to_sync(exercise)()

    @patch("apps.assistantapi.consumers.process_audio_capture")
    def test_audio_protocol_streams_generated_pcm(self, process_capture):
        with tempfile.TemporaryDirectory() as directory:
            audio_path = Path(directory) / "reply.wav"
            with wave.open(str(audio_path), "wb") as audio:
                audio.setnchannels(1)
                audio.setsampwidth(2)
                audio.setframerate(24000)
                audio.writeframes(b"\x01\x00" * 16)
            process_capture.return_value = {"answer": "resposta", "audio_path": audio_path}

            async def exercise():
                with override_settings(ESP32_WS_TOKEN="test-token", ESP32_AUDIO_CHUNK_BYTES=8):
                    communicator = WebsocketCommunicator(
                        application,
                        "/ws/esp32/?device=purple-esp32&token=test-token",
                    )
                    connected, _ = await communicator.connect()
                    self.assertTrue(connected)
                    await communicator.receive_json_from()
                    await communicator.send_json_to({
                        "type": "audio_start", "session_id": "stream-session",
                        "format": "pcm_s16le", "sample_rate": 16000, "channels": 1,
                    })
                    await communicator.receive_json_from()
                    await communicator.send_to(bytes_data=b"\x00\x00")
                    await communicator.send_json_to({"type": "audio_end"})
                    self.assertEqual((await communicator.receive_json_from())["type"], "processing")
                    self.assertEqual((await communicator.receive_json_from())["type"], "response_text")
                    self.assertEqual((await communicator.receive_json_from())["type"], "playback_start")
                    self.assertEqual(await communicator.receive_from(), b"\x01\x00" * 4)
                    self.assertEqual(await communicator.receive_from(), b"\x01\x00" * 4)
                    self.assertEqual(await communicator.receive_from(), b"\x01\x00" * 4)
                    self.assertEqual(await communicator.receive_from(), b"\x01\x00" * 4)
                    self.assertEqual((await communicator.receive_json_from())["type"], "playback_end")
                    await communicator.disconnect()

            async_to_sync(exercise)()

    def test_group_forwards_audio_stop_and_volume_without_breaking_mouth(self):
        async def exercise():
            with override_settings(ESP32_WS_TOKEN="test-token"):
                communicator = WebsocketCommunicator(
                    application,
                    "/ws/esp32/?device=purple-esp32&token=test-token",
                )
                connected, _ = await communicator.connect()
                self.assertTrue(connected)
                await communicator.receive_json_from()

                channel_layer = get_channel_layer()
                await channel_layer.group_send(
                    "mouth_device_purple-esp32",
                    {
                        "type": "audio.command",
                        "id": "42",
                        "url": "http://192.168.21.139:8000/media/reply.wav",
                        "format": "wav",
                        "duration": None,
                        "mouth_delay_ms": 0,
                    },
                )
                self.assertEqual((await communicator.receive_json_from())["type"], "audio")

                await channel_layer.group_send(
                    "mouth_device_purple-esp32",
                    {"type": "volume.command", "value": 0.5},
                )
                self.assertEqual(await communicator.receive_json_from(), {"type": "volume", "value": 0.5})

                await channel_layer.group_send(
                    "mouth_device_purple-esp32",
                    {"type": "audio.stop.command", "id": "42"},
                )
                self.assertEqual(await communicator.receive_json_from(), {"type": "audio_stop"})
                await communicator.disconnect()

        async_to_sync(exercise)()
