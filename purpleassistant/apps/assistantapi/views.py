from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.utils import timezone

from apps.assistantapi.models import ESP32Audio
from apps.assistantapi.services.chat_service import ask_chatgpt
from apps.assistantapi.services.tts_service import generate_audio
from apps.assistantapi.services.esp32_service import notify_esp32
from apps.reportscontent.utils import create_log
from openai import OpenAI
from django.conf import settings

import os
import tempfile

import threading

from faster_whisper import WhisperModel

# Modelo carregado uma vez quando o Django inicia
model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)

# ======================================================
#  CHAT DO DASHBOARD (SEM AUTENTICAÇÃO DE SESSÃO)
# ======================================================
@api_view(['POST'])
@permission_classes([AllowAny])   # <— LIBERA API
def ask_view(request):

    question = request.data.get("question", "").strip()
    if not question:
        return Response({"error": "Pergunta vazia"}, status=400)

    # 1 — Pede resposta ao ChatGPT
    answer = ask_chatgpt(question)

    # 2 — Gera áudio
    audio_path = generate_audio(answer)

    if not audio_path:
        return Response({"error": "Falha ao gerar áudio"}, status=500)

    relative_path = audio_path.replace("media/", "")

    # 3 — Salva no banco
    esp_file = ESP32Audio.objects.create(
        text=answer,
        audio_file=relative_path,
        user=request.user if request.user.is_authenticated else None
    )

    full_url = request.build_absolute_uri("/media/" + esp_file.audio_file.name)

    # 4 — Envia para o ESP32 em thread separada
    threading.Thread(
        target=notify_esp32,
        args=(full_url, answer),
        daemon=True
    ).start()

    return Response({
        "question": question,
        "answer": answer,
        "audio_url": full_url
    })



# ======================================================
#  TTS MANUAL (SEM AUTENTICAÇÃO)
# ======================================================
@api_view(['POST'])
@permission_classes([AllowAny])
def generate_view(request):

    text = request.data.get("text", "").strip()
    if not text:
        return Response({"error": "Texto vazio"}, status=400)

    audio_path = generate_audio(text)

    if not audio_path:
        return Response({"error": "Erro no TTS"}, status=500)

    relative_path = audio_path.replace("media/", "")
    full_url = request.build_absolute_uri("/media/" + relative_path)

    return Response({"url": full_url})



# ======================================================
#  ESP32 — PÚBLICO
# ======================================================
@api_view(['GET'])
@permission_classes([AllowAny])
def esp32_latest_audio(request):

    try:
        item = ESP32Audio.objects.filter(delivered=False).order_by("-created_at").first()

        if not item:
            return Response({"status": "no_audio"})

        full_url = request.build_absolute_uri("/media/" + item.audio_file.name)

        # Marca como entregue
        item.delivered = True
        item.delivered_at = timezone.now()
        item.save()

        create_log(
            type="info",
            source="ESP32",
            message="ESP32 buscou áudio",
            details=f"ID: {item.id} | URL: {full_url}"
        )

        return Response({
            "status": "ok",
            "audio_url": full_url,
            "text": item.text
        })

    except Exception as e:

        create_log(
            type="error",
            source="ESP32",
            message="Erro ao buscar áudio",
            details=str(e)
        )

        return Response({"error": str(e)}, status=500)


def transcribe_audio(audio_path):
    segments, info = model.transcribe(
        audio_path,
        language="pt"
    )

    text = " ".join(
        segment.text.strip()
        for segment in segments
    )

    return text.strip()



# ======================================================
# TRANSCREVER ÁUDIO I2S → TEXTO
# WHISPER LOCAL
# ======================================================
@api_view(["POST"])
@permission_classes([AllowAny])
def transcribe_view(request):

    audio = request.FILES.get("audio")

    if not audio:
        return Response(
            {"error": "Nenhum arquivo de áudio enviado"},
            status=400
        )

    temp_path = None

    try:

        # ==========================================
        # SALVAR ÁUDIO TEMPORARIAMENTE
        # ==========================================

        suffix = os.path.splitext(audio.name)[1] or ".wav"

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix
        ) as temp_file:

            for chunk in audio.chunks():
                temp_file.write(chunk)

            temp_path = temp_file.name

        # ==========================================
        # WHISPER LOCAL
        # ==========================================

        text = transcribe_audio(temp_path)

        if not text:
            return Response(
                {
                    "error": "Não foi possível identificar fala no áudio"
                },
                status=400
            )

        # ==========================================
        # LOG
        # ==========================================

        create_log(
            type="info",
            source="AssistantAPI",
            message="Áudio transcrito com sucesso",
            details=f"Texto: {text}"
        )

        # ==========================================
        # RESPOSTA
        # ==========================================

        return Response({
            "status": "ok",
            "text": text
        })

    except Exception as e:

        create_log(
            type="error",
            source="AssistantAPI",
            message="Erro na transcrição do áudio",
            details=str(e)
        )

        return Response(
            {"error": str(e)},
            status=500
        )

    finally:

        # ==========================================
        # APAGAR ARQUIVO TEMPORÁRIO
        # ==========================================

        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)