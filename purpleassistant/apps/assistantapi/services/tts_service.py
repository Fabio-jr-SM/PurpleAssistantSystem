from django.conf import settings
from openai import OpenAI
import uuid
from pathlib import Path
import os
from apps.reportscontent.utils import create_log

def generate_audio(text: str):
    try:
        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        # Garante que a pasta /media existe
        media_path = Path(settings.MEDIA_ROOT)
        media_path.mkdir(parents=True, exist_ok=True)

        # Nome do arquivo
        filename = f"tts_{uuid.uuid4().hex}.wav"
        file_path = media_path / filename

        response = client.audio.speech.create(
            model="gpt-4o-mini-tts",
            voice="alloy",
            input=text
        )

        response.stream_to_file(file_path)

        create_log(
            type="info",
            source="AssistantAPI",
            message="Áudio gerado com sucesso",
            details=f"Arquivo: {file_path}"
        )

        # Retorna a URL relativa, não o caminho absoluto
        return f"{settings.MEDIA_URL}{filename}"

    except Exception as e:
        create_log(
            type="error",
            source="AssistantAPI",
            message="Erro ao gerar áudio",
            details=str(e)
        )
        return None
