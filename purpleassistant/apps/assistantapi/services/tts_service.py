from django.conf import settings
from pathlib import Path
import uuid
import wave

from google import genai
from google.genai import types

from apps.reportscontent.utils import create_log


# ======================================================
# GEMINI TTS
# TEXTO → ÁUDIO WAV
# ======================================================

def generate_audio(text: str):

    try:

        # ==================================================
        # VALIDAR TEXTO
        # ==================================================

        if not text or not text.strip():

            create_log(
                type="error",
                source="AssistantAPI",
                message="Texto vazio para TTS",
                details="Nenhum texto foi enviado para generate_audio()"
            )

            return None

        text = text.strip()

        # ==================================================
        # CLIENT GEMINI
        # ==================================================

        client = genai.Client(
            api_key=settings.GEMINI_API_KEY
        )

        # ==================================================
        # PASTA MEDIA
        # ==================================================

        media_path = Path(settings.MEDIA_ROOT)

        media_path.mkdir(
            parents=True,
            exist_ok=True
        )

        # ==================================================
        # NOME DO ARQUIVO
        # ==================================================

        filename = f"tts_{uuid.uuid4().hex}.wav"

        file_path = media_path / filename

        # ==================================================
        # GEMINI TTS
        # ==================================================

        tts_prompt = (
            "Generate audio only. Do not return text or explanations. "
            "Read the following transcript exactly in Brazilian Portuguese. "
            "TRANSCRIPT:\n"
            f"{text}"
        )

        response = client.models.generate_content(
            model="gemini-2.5-flash-preview-tts",

            contents=tts_prompt,

            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],

                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name="Kore"
                        )
                    )
                )
            )
        )

        # ==================================================
        # VALIDAR RESPOSTA
        # ==================================================

        if not response.candidates:

            create_log(
                type="error",
                source="AssistantAPI",
                message="Gemini não retornou candidates",
                details=str(response)
            )

            return None

        candidate = response.candidates[0]

        if not candidate.content:
            create_log(
                type="error",
                source="AssistantAPI",
                message="Gemini não retornou conteúdo",
                details=str(response)
            )

            return None

        if not candidate.content.parts:

            create_log(
                type="error",
                source="AssistantAPI",
                message="Gemini não retornou parts",
                details=str(response)
            )

            return None

        # ==================================================
        # PROCURAR O ÁUDIO
        # ==================================================

        audio_data = None

        for part in candidate.content.parts:

            if part.inline_data and part.inline_data.data:

                audio_data = part.inline_data.data
                break

        if not audio_data:

            create_log(
                type="error",
                source="AssistantAPI",
                message="Gemini não retornou dados de áudio",
                details=str(response)
            )

            return None

        # ==================================================
        # SALVAR PCM COMO WAV
        # ==================================================

        with wave.open(str(file_path), "wb") as wav_file:

            # Gemini retorna PCM mono
            wav_file.setnchannels(1)

            # PCM 16-bit
            wav_file.setsampwidth(2)

            # Taxa utilizada pelo Gemini TTS
            wav_file.setframerate(24000)

            wav_file.writeframes(audio_data)

        # ==================================================
        # VERIFICAR ARQUIVO
        # ==================================================

        if not file_path.exists():

            create_log(
                type="error",
                source="AssistantAPI",
                message="Arquivo WAV não foi criado",
                details=f"Caminho: {file_path}"
            )

            return None

        # ==================================================
        # VERIFICAR TAMANHO
        # ==================================================

        file_size = file_path.stat().st_size

        if file_size <= 44:

            create_log(
                type="error",
                source="AssistantAPI",
                message="Arquivo WAV parece estar vazio",
                details=f"Tamanho: {file_size} bytes"
            )

            file_path.unlink(missing_ok=True)

            return None

        # ==================================================
        # LOG
        # ==================================================

        create_log(
            type="info",
            source="AssistantAPI",
            message="Áudio Gemini gerado com sucesso",
            details=(
                f"Arquivo: {file_path} | "
                f"Tamanho: {file_size} bytes | "
                f"Texto: {text[:150]}"
            )
        )

        # ==================================================
        # RETORNO
        # ==================================================

        return f"media/{filename}"

    except Exception as e:

        create_log(
            type="error",
            source="AssistantAPI",
            message="Erro ao gerar áudio com Gemini",
            details=str(e)
        )

        return None
