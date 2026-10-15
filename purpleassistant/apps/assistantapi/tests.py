from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from .services.transcription_service import transcribe_audio


class TranscriptionPersistenceTests(TestCase):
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
