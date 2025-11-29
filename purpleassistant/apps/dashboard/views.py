from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
import requests
from apps.assistantapi.services.openai_client import ask_chatgpt
from apps.history.models import InteractionHistory
from datetime import date, timedelta
from apps.reportscontent.utils import create_log


# ============================
# DASHBOARD
# ============================

@login_required(login_url="users:login_page")
def dashboard(request):

    today = date.today()
    yesterday = today - timedelta(days=1)

    # Interações de hoje
    interactions_today = InteractionHistory.objects.filter(
        timestamp__date=today,
        user=request.user
    ).count()

    # Crescimento percentual
    yesterday_count = InteractionHistory.objects.filter(
        timestamp__date=yesterday,
        user=request.user
    ).count()

    if yesterday_count == 0:
        growth_percent = 0
    else:
        growth_percent = ((interactions_today - yesterday_count) / yesterday_count) * 100

    # Última interação do usuário
    last = InteractionHistory.objects.filter(user=request.user).order_by("-timestamp").first()

    # Contexto único e completo
    context = {
        "system_status": "Operacional",
        "interactions_today": interactions_today,
        "growth_percent": round(growth_percent, 1),
        "esp32_online": True,
        "last": last,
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
            res = requests.post(url, json={"question": pergunta}, timeout=8).json()

            resposta = res.get("answer", "Erro")
            audio_url = res.get("audio_url")

            # Salva histórico
            InteractionHistory.objects.create(
                user=request.user,
                question=pergunta,
                response=resposta,
                input_type="text",
                status="success",
                duration=0,
                device="Dashboard",
                category="Geral"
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
                input_type="text",
                status="error",
                duration=0,
                device="Dashboard",
                category="Geral"
            )

            return redirect("dashboard:dashboard")

    # Se GET → volta ao dashboard
    return redirect("dashboard:dashboard")
