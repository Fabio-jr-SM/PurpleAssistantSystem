from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
import requests
from apps.assistantapi.services.openai_client import ask_chatgpt
from apps.history.models import InteractionHistory
from datetime import date, timedelta
from apps.reportscontent.utils import create_log
from apps.networkconfig.models import DeviceStatus
from django.utils import timezone


# ============================
# DASHBOARD PRINCIPAL
# ============================
@login_required(login_url="users:login_page")
def dashboard(request):
    today = date.today()
    yesterday = today - timedelta(days=1)

    # Interações do usuário logado
    interactions_today = InteractionHistory.objects.filter(
        timestamp__date=today,
        user=request.user
    ).count()

    interactions_yesterday = InteractionHistory.objects.filter(
        timestamp__date=yesterday,
        user=request.user
    ).count()

    growth_percent = (
        ((interactions_today - interactions_yesterday) / interactions_yesterday) * 100
        if interactions_yesterday > 0 else 0
    )

    # Última interação do usuário logado
    last = InteractionHistory.objects.filter(
        user=request.user
    ).order_by("-timestamp").first()

    audio_url = last.audio_file.url if last and last.audio_file else None

    # Status do ESP32
    esp32_status = DeviceStatus.objects.first()
    esp32_online = False
    if esp32_status and esp32_status.last_seen:
        now = timezone.now()
        if (now - esp32_status.last_seen).total_seconds() <= 10:
            esp32_online = True

    context = {
        "interactions_today": interactions_today,
        "growth_percent": round(growth_percent, 1),
        "last": last,
        "audio_url": audio_url,
        "esp32_online": esp32_online,
    }

    return render(request, "dashboard/dashboard.html", context)



# ============================
# CHAT PAGE (POST → envia pergunta)
# ============================
@login_required(login_url="users:login_page")
def chat_page(request):

    if request.method == "POST":
        pergunta = request.POST.get("mensagem", "").strip()

        if not pergunta:
            create_log(
                type="warning",
                user=request.user,
                source="Dashboard",
                message="Pergunta vazia enviada",
                details=""
            )
            return redirect("dashboard:dashboard")

        try:
            # URL da API interna
            url = request.build_absolute_uri("/assistantapi/ask/")

            # Envia pergunta normalmente (API agora é pública)
            res = requests.post(
                url,
                json={"question": pergunta},
                timeout=700
            ).json()

            resposta = res.get("answer", "Erro")
            audio_url = res.get("audio_url")

            relative_audio_path = None
            if audio_url:
                relative_audio_path = audio_url.replace(
                    request.build_absolute_uri('/media/'),
                    ''
                )

            # Salvar histórico
            InteractionHistory.objects.create(
                user=request.user,
                question=pergunta,
                response=resposta,
                input_type="text",
                status="success",
                duration=0,
                device="Dashboard",
                category="Geral",
                audio_file=relative_audio_path
            )

            create_log(
                type="info",
                user=request.user,
                source="Dashboard",
                message="Interação registrada",
                details=f"Pergunta: {pergunta}"
            )

            return redirect("dashboard:dashboard")

        except Exception as e:

            create_log(
                type="error",
                user=request.user,
                source="Dashboard",
                message="Falha ao enviar mensagem",
                details=str(e)
            )

            InteractionHistory.objects.create(
                user=request.user,
                question=pergunta,
                response="Erro ao processar mensagem.",
                input_type="text",
                status="error",
                duration=0,
                device="Dashboard",
                category="Geral",
                audio_file=None
            )

            return redirect("dashboard:dashboard")

    return redirect("dashboard:dashboard")
