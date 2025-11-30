from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
import requests
from apps.assistantapi.services.openai_client import ask_chatgpt
from apps.history.models import InteractionHistory
from datetime import date, timedelta, datetime
from apps.reportscontent.utils import create_log
from apps.networkconfig.models import DeviceStatus
from django.utils import timezone

@login_required(login_url="users:login_page")
def dashboard(request):
    today = date.today()
    yesterday = today - timedelta(days=1)

    # Interações de hoje e ontem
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
        if interactions_yesterday else 0
    )

    # Última interação
    last = InteractionHistory.objects.filter(user=request.user).order_by("-timestamp").first()
    audio_url = last.audio_file.url if last and last.audio_file else None

    # Status do ESP32 baseado no last_seen
    esp32_status = DeviceStatus.objects.first()
    esp32_online = False
    if esp32_status and esp32_status.last_seen:
        now = timezone.now()
        # considera online se reportou nos últimos 10 segundos
        if (now - esp32_status.last_seen).total_seconds() <= 10:
            esp32_online = True

    context = {
        "interactions_today": interactions_today,
        "growth_percent": round(growth_percent, 1),
        "last": last,
        "esp32_online": esp32_online,
        'audio_url':audio_url
    }

    return render(request, "dashboard/dashboard.html", context)




# ============================
# CHAT PAGE → usada pelo dashboard
# ============================

@login_required(login_url="users:login_page")
def chat_page(request):

    if request.method == "POST":
        pergunta = request.POST.get("mensagem")

        try:
            # Chama a API interna
            url = request.build_absolute_uri("/assistantapi/ask/")
            res = requests.post(url, json={"question": pergunta}, timeout=60).json()

            resposta = res.get("answer", "Erro")
            audio_url = res.get("audio_url")

            # extrai apenas o caminho relativo se precisar do FileField
            relative_audio_path = audio_url.replace(request.build_absolute_uri('/media/'), '')
            print(relative_audio_path)
            # Salva histórico
            InteractionHistory.objects.create(
                user=request.user,
                question=pergunta,
                response=resposta,
                input_type="text",
                status="success",
                duration=0,
                device="Dashboard",
                category="Geral",
                audio_file=relative_audio_path if audio_url else None
            )

            create_log(
                type="info",
                source="Dashboard",
                message="Interação registrada",
                details=f"Pergunta: {pergunta}"
            )

            # O POST deve sempre dar redirect (PRINCIPAL AJUSTE)
            return redirect("dashboard:dashboard")

        except Exception as e:

            create_log(
                type="error",
                source="Dashboard",
                message="Falha ao enviar mensagem",
                details=str(e)
            )

            # Salva histórico com erro
            InteractionHistory.objects.create(
                user=request.user,
                question=pergunta,
                response="Erro ao processar mensagem.",
                audio_file=audio_url,
                input_type="text",
                status="error",
                duration=0,
                device="Dashboard",
                category="Geral"
            )

            return redirect("dashboard:dashboard")

    # Se GET → volta ao dashboard
    return redirect("dashboard:dashboard")
