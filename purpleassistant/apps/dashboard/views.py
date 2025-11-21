from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.conf import settings
from openai import OpenAI
from apps.history.models import InteractionHistory
from datetime import datetime
from django.db.models import Count
from datetime import date
from apps.reportscontent.utils import create_log

@login_required(login_url="users:login_page")
def dashboard(request):

    # Interações de hoje
    today = date.today()
    interactions_today = InteractionHistory.objects.filter(timestamp__date=today).count()

    # Crescimento percentual (base: ontem)
    yesterday_count = InteractionHistory.objects.filter(
        timestamp__date=today.replace(day=today.day - 1)
    ).count()

    if yesterday_count == 0:
        growth_percent = 0
    else:
        growth_percent = ((interactions_today - yesterday_count) / yesterday_count) * 100

    # Status do sistema (mock — pode depois integrar com sua API real)
    system_status = "Operacional"
    esp32_online = True  # ou alguma checagem via backend/API

    context = {
        "system_status": system_status,
        "interactions_today": interactions_today,
        "growth_percent": round(growth_percent, 1),
        "esp32_online": esp32_online,
    }

    last = InteractionHistory.objects.filter(user=request.user).order_by('-timestamp').first()

    return render(request, "dashboard/dashboard.html", {
        "last": last,
        "context":context
    })


@login_required(login_url="users:login_page")
def chat_page(request):
    resposta = ""
    pergunta = ""
    input_type = "text"

    if request.method == "POST":
        pergunta = request.POST.get("mensagem")

        try:
            client = OpenAI(api_key=settings.OPENAI_API_KEY)

            res = client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": pergunta}]
            )

            resposta = res.choices[0].message.content

            # ---- SALVAR NO BANCO ----
            item = InteractionHistory.objects.create(
                user=request.user,
                question=pergunta,
                response=resposta,
                input_type=input_type,
                status="success",
                duration=0,
                device="Sistema",
                category="Geral"
            )

            # ---- LOG AUTOMÁTICO ----
            create_log(
                type="info",
                source="ChatGPT",
                message="Interação realizada com sucesso",
                details=f"Usuário: {request.user.username} | ID: {item.id} | Pergunta: {pergunta}"
            )

        except Exception as e:

            # salvar histórico como erro
            item = InteractionHistory.objects.create(
                user=request.user,
                question=pergunta,
                response="Erro ao gerar resposta",
                input_type=input_type,
                status="error",
                duration=0,
                device="Sistema",
                category="Geral"
            )

            # log de erro
            create_log(
                type="error",
                source="ChatGPT",
                message="Erro ao processar pergunta",
                details=str(e)
            )

            resposta = "Ocorreu um erro ao processar sua pergunta."

    # buscar último registro para mostrar no dashboard
    last = InteractionHistory.objects.filter(user=request.user).order_by('-timestamp').first()

    return render(request, "dashboard/dashboard.html", {
        "last": last
    })
