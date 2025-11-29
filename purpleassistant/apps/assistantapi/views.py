from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.utils import timezone
from django.conf import settings

from apps.assistantapi.models import ESP32Audio
from apps.assistantapi.services.chat_service import ask_chatgpt
from apps.assistantapi.services.tts_service import generate_audio
from apps.assistantapi.services.esp32_service import notify_esp32

from apps.reportscontent.utils import create_log
import threading


# --------------------------
# CHAT: /assistantapi/ask/
# --------------------------
@api_view(['POST'])
def ask_view(request):

    question = request.data.get("question", "")
    
    if not question:
        return Response({"error": "Pergunta vazia"}, status=400)

    # 1. Obter resposta
    answer = ask_chatgpt(question)

    # 2. Gerar áudio
    audio_path = generate_audio(answer)

    if audio_path:
        # 3. Registrar no banco
        esp_file = ESP32Audio.objects.create(
            text=answer,
            audio_file=audio_path.replace("media/", "")
        )

        full_url = request.build_absolute_uri("/media/" + esp_file.audio_file.name)

        # 4. Enviar para ESP32 em uma THREAD pra não travar o Dashboard
        threading.Thread(
            target=notify_esp32,
            args=(full_url, answer),
            daemon=True
        ).start()

        # 5. Retorna imediatamente para o dashboard
        return Response({
            "question": question,
            "answer": answer,
            "audio_url": full_url
        })

    return Response({"error": "Falha ao gerar áudio"}, status=500)



# --------------------------
# TTS manual: /generate/
# --------------------------
@api_view(['POST'])
def generate_view(request):
    text = request.data.get("text", "")

    if not text:
        return Response({"error": "Texto vazio"}, status=400)

    audio_path = generate_audio(text)

    if not audio_path:
        return Response({"error": "Erro no TTS"}, status=500)

    url = request.build_absolute_uri("/media/" + audio_path.replace("media/", ""))

    return Response({"url": url})



# -------------------------------------
# ESP32 busca último áudio disponível
# GET /esp32/latest-audio/
# -------------------------------------
@api_view(['GET'])
def esp32_latest_audio(request):
    try:
        item = ESP32Audio.objects.filter(delivered=False).order_by("-created_at").first()

        if not item:
            return Response({"status": "no_audio"})

        full_url = request.build_absolute_uri("/media/" + item.audio_file.name)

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
