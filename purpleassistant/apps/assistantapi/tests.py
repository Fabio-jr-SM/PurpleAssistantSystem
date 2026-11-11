from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.test import SimpleTestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator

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
