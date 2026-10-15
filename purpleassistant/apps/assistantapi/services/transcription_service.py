from google import genai
from google.genai import types
from django.conf import settings

from apps.reportscontent.utils import create_log


def transcribe_audio(audio_file) -> str:
    """Transcreve um arquivo de áudio usando o Gemini, sem baixar modelos locais."""
    try:
        audio_bytes = audio_file.read()
        if not audio_bytes:
            raise ValueError("O arquivo de áudio está vazio.")

        mime_type = (audio_file.content_type or "audio/webm").split(";")[0]
        if not mime_type.startswith("audio/"):
            raise ValueError("O arquivo enviado não é um formato de áudio válido.")

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=[
                (
                    "Transcreva este áudio em português do Brasil. "
                    "Retorne somente o texto falado, sem explicações adicionais."
                ),
                types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
            ],
        )

        text = (response.text or "").strip()
        if not text:
            raise ValueError("O Gemini não retornou uma transcrição.")

        create_log(
            type="info",
            source="AssistantAPI",
            message="Áudio transcrito com sucesso",
            details=f"Texto: {text[:500]}",
        )
        return text

    except Exception as error:
        create_log(
            type="error",
            source="AssistantAPI",
            message="Erro na transcrição do áudio",
            details=str(error),
        )
        raise
