from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
import requests
from django.db.models import Avg, Q
from apps.history.models import InteractionHistory
from datetime import timedelta
from apps.reportscontent.utils import create_log
from apps.reportscontent.models import SystemLog
from apps.networkconfig.models import DeviceStatus
from django.utils import timezone


# ============================
# DASHBOARD PRINCIPAL
# ============================
@login_required(login_url="users:login_page")
def dashboard(request):
    profile = getattr(request.user, "profile", None)
    is_admin = request.user.is_superuser or getattr(profile, "role", "") == "admin"
    welcome_audio_url = request.session.pop("welcome_audio_url", None)
    welcome_message = request.session.pop("welcome_message", None)
    today = timezone.localdate()
    yesterday = today - timedelta(days=1)

    history_queryset = InteractionHistory.objects.filter(user=request.user)
    logs_queryset = SystemLog.objects.filter(
        Q(user=request.user) | Q(user__isnull=True)
    ) if is_admin else SystemLog.objects.none()

    # Interações do usuário logado
    interactions_today = history_queryset.filter(timestamp__date=today).count()

    interactions_yesterday = history_queryset.filter(timestamp__date=yesterday).count()

    growth_percent = (
        ((interactions_today - interactions_yesterday) / interactions_yesterday) * 100
        if interactions_yesterday > 0 else 0
    )

    # Última interação do usuário logado
    last = history_queryset.order_by("-timestamp").first()

    audio_url = last.audio_file.url if last and last.audio_file else None

    # Status do ESP32
    esp32_status = DeviceStatus.objects.first() if is_admin else None
    esp32_online = False
    if esp32_status and esp32_status.last_seen:
        now = timezone.now()
        if (now - esp32_status.last_seen).total_seconds() <= 10:
            esp32_online = True

    total_interactions = history_queryset.count()
    successful_interactions = history_queryset.filter(status="success").count()
    failed_interactions = history_queryset.filter(status="error").count()
    success_rate = round(
        (successful_interactions / total_interactions) * 100,
        1,
    ) if total_interactions else 0
    average_duration = round(
        history_queryset.aggregate(avg=Avg("duration"))["avg"] or 0,
        2,
    )

    chart_labels = []
    conversation_counts = []
    log_counts = []
    for days_ago in range(6, -1, -1):
        current_day = today - timedelta(days=days_ago)
        chart_labels.append(current_day.strftime("%d/%m"))
        conversation_counts.append(
            history_queryset.filter(timestamp__date=current_day).count()
        )
        log_counts.append(
            logs_queryset.filter(timestamp__date=current_day).count()
        )

    chart_data = {
        "labels": chart_labels,
        "conversation_counts": conversation_counts,
        "log_counts": log_counts,
        "interaction_types": [
            history_queryset.filter(input_type="text").count(),
            history_queryset.filter(input_type="audio").count(),
        ],
        "log_types": [
            logs_queryset.filter(type="info").count(),
            logs_queryset.filter(type="warning").count(),
            logs_queryset.filter(type="error").count(),
        ],
    }

    context = {
        "interactions_today": interactions_today,
        "growth_percent": round(growth_percent, 1),
        "last": last,
        "audio_url": audio_url,
        "esp32_online": esp32_online,
        "total_interactions": total_interactions,
        "successful_interactions": successful_interactions,
        "failed_interactions": failed_interactions,
        "success_rate": success_rate,
        "average_duration": average_duration,
        "text_interactions": history_queryset.filter(input_type="text").count(),
        "audio_interactions": history_queryset.filter(input_type="audio").count(),
        "total_logs": logs_queryset.count(),
        "recent_logs": logs_queryset[:8],
        "chart_data": chart_data,
        "welcome_audio_url": welcome_audio_url,
        "welcome_message": welcome_message,
        "is_admin": is_admin,
        "profile": profile,
        "recent_interactions": history_queryset.order_by("-timestamp")[:5],
    }

    return render(request, "dashboard/dashboard.html", context)


@login_required(login_url="users:login_page")
def learning(request):
    """Área de aprendizagem que resume as preferências e leva à conversa."""
    profile = getattr(request.user, "profile", None)
    return render(request, "dashboard/learning.html", {"profile": profile})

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
            api_response = requests.post(
                url,
                json={"question": pergunta},
                cookies=request.COOKIES,
                headers={
                    "X-Requested-With": "XMLHttpRequest",
                    "X-CSRFToken": request.COOKIES.get("csrftoken", ""),
                },
                timeout=700
            )
            res = api_response.json()

            if not api_response.ok or "answer" not in res:
                raise RuntimeError(res.get("error", "A API não retornou uma resposta válida."))

            resposta = res.get("answer", "Erro")
            audio_url = res.get("audio_url")

            relative_audio_path = None
            if audio_url:
                relative_audio_path = audio_url.replace(
                    request.build_absolute_uri('/media/'),
                    ''
                )

            input_type = request.POST.get("input_type", "text")
            if input_type not in {"text", "audio"}:
                input_type = "text"

            # Salvar histórico
            InteractionHistory.objects.create(
                user=request.user,
                question=pergunta,
                response=resposta,
                input_type=input_type,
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

            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({
                    "status": "success",
                    "question": pergunta,
                    "response": resposta,
                    "audio_url": audio_url,
                })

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

            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse(
                    {
                        "status": "error",
                        "error": "Não foi possível processar sua mensagem.",
                    },
                    status=500,
                )

            return redirect("dashboard:dashboard")

    return redirect("dashboard:dashboard")
