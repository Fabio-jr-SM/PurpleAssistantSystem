from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.utils import timezone

from apps.assistantapi.models import ESP32Audio
from apps.history.models import InteractionHistory
from apps.assistantapi.services.chat_service import ask_chatgpt, create_live_ephemeral_token
from apps.assistantapi.services.tts_service import generate_audio
from apps.assistantapi.services.transcription_service import transcribe_audio
from apps.assistantapi.services.esp32_service import notify_esp32
from apps.reportscontent.utils import create_log
from openai import OpenAI
from django.conf import settings

import threading
import re


@api_view(["POST"])
def live_token_view(request):
    """Issue a constrained, single-use token for the browser Live session."""
    try:
        token = create_live_ephemeral_token()
        create_log(
            type="info",
            source="Gemini Live",
            message="Token efêmero Live emitido",
            details="Token de uso único emitido; valor omitido por segurança.",
            user=request.user,
        )
        return Response({"token": token})
    except Exception as error:
        safe_error = re.sub(r"access_token=[^\s&]+", "access_token=[redacted]", str(error), flags=re.IGNORECASE)
        create_log(
            type="error",
            source="Gemini Live",
            message="Falha ao criar token Gemini Live",
            details=safe_error,
            user=request.user if request.user.is_authenticated else None,
        )
        return Response(
            {"error": "Não foi possível iniciar a conversa em tempo real."},
            status=503,
        )


@api_view(["POST"])
def live_interaction_view(request):
    """Persist one completed Live turn in the same chat history as text turns."""
    question = request.data.get("question", "").strip()
    response_text = request.data.get("response", "").strip()
    if not question or not response_text:
        create_log(
            type="warning",
            source="Gemini Live",
            message="Turno Live rejeitado",
            details="Pergunta ou resposta vazia.",
            user=request.user,
        )
        return Response({"error": "A interação Live precisa de pergunta e resposta."}, status=400)

    try:
        duration = max(0, min(float(request.data.get("duration", 0)), 86400))
    except (TypeError, ValueError):
        duration = 0

    interaction = InteractionHistory.objects.create(
        user=request.user,
        question=question,
        response=response_text,
        input_type="audio",
        status="success",
        duration=duration,
        device="Gemini Live",
        category="Geral",
    )
    create_log(
        type="info",
        source="Gemini Live",
        message="Interação Gemini Live registrada",
        details=f"Interação: {interaction.id}",
        user=request.user,
    )
    return Response({"status": "success", "interaction_id": interaction.id}, status=201)


@api_view(["POST"])
def live_event_view(request):
    """Store a sanitized browser-side Live diagnostic event for reports."""
    event = re.sub(r"access_token=[^\s&]+", "access_token=[redacted]", str(request.data.get("event", "")), flags=re.IGNORECASE).strip()[:80]
    level = str(request.data.get("level", "info")).strip().lower()
    phase = str(request.data.get("phase", "client")).strip()[:40]
    details = re.sub(r"access_token=[^\s&]+", "access_token=[redacted]", str(request.data.get("details", "")), flags=re.IGNORECASE).strip()[:1000]
    if not event:
        return Response({"error": "Evento Live ausente."}, status=400)
    if level not in {"info", "warning", "error"}:
        level = "info"

    create_log(
        type=level,
        source="Gemini Live",
        message=f"Live: {event}",
        details=f"Fase: {phase}. {details}".strip(),
        user=request.user,
    )
    return Response({"status": "logged"}, status=201)

# ======================================================
#  CHAT DO DASHBOARD (SEM AUTENTICAÇÃO DE SESSÃO)
# ======================================================
@api_view(['POST'])
@permission_classes([AllowAny])   # <— LIBERA API
def ask_view(request):

    question = request.data.get("question", "").strip()
    if not question:
        create_log("warning", "AssistantAPI", "Pergunta vazia recebida", "ask/", request.user if request.user.is_authenticated else None)
        return Response({"error": "Pergunta vazia"}, status=400)

    create_log("info", "AssistantAPI", "Processamento de pergunta iniciado", f"Pergunta: {question}", request.user if request.user.is_authenticated else None)

    # 1 — Pede resposta ao ChatGPT
    answer = ask_chatgpt(
        question,
        user=request.user if request.user.is_authenticated else None,
    )

    # 2 — Gera áudio
    audio_path = generate_audio(answer)

    if not audio_path:
        create_log("error", "AssistantAPI", "Falha ao gerar áudio da resposta", "ask/")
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

    create_log("info", "AssistantAPI", "Pergunta processada com sucesso", f"Áudio: {esp_file.id}", request.user if request.user.is_authenticated else None)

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
        create_log("warning", "AssistantAPI", "Texto vazio recebido para TTS", "generate/")
        return Response({"error": "Texto vazio"}, status=400)

    audio_path = generate_audio(text)

    if not audio_path:
        create_log("error", "AssistantAPI", "Falha ao gerar áudio via TTS", "generate/")
        return Response({"error": "Erro no TTS"}, status=500)

    relative_path = audio_path.replace("media/", "")
    full_url = request.build_absolute_uri("/media/" + relative_path)

    create_log("info", "AssistantAPI", "Áudio TTS gerado com sucesso", f"Texto com {len(text)} caracteres")
    return Response({"url": full_url})


@api_view(["POST"])
@permission_classes([AllowAny])
def transcribe_view(request):
    audio = request.FILES.get("audio")
    if not audio:
        create_log("warning", "AssistantAPI", "Nenhum áudio recebido para transcrição", "transcribe/")
        return Response({"error": "Nenhum arquivo de áudio enviado."}, status=400)

    try:
        create_log("info", "AssistantAPI", "Transcrição de áudio iniciada", f"Arquivo: {audio.name}")
        text = transcribe_audio(audio)
        create_log("info", "AssistantAPI", "Áudio transcrito com sucesso", f"Caracteres: {len(text)}")
        return Response({"status": "ok", "text": text})
    except ValueError as error:
        create_log("warning", "AssistantAPI", "Áudio rejeitado na transcrição", str(error))
        return Response(
            {
                "error": str(error),
                "code": "speech_not_detected",
            },
            status=422,
        )
    except Exception as error:
        create_log("error", "AssistantAPI", "Falha na transcrição do áudio", str(error))
        error_message = "Não foi possível transcrever o áudio."
        if settings.DEBUG:
            error_message = f"{error_message} Detalhes: {error}"
        return Response(
            {"error": error_message},
            status=500,
        )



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
