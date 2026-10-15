from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import InteractionHistory
from django.db.models import Avg
import json
from django.http import JsonResponse

@login_required(login_url='users:login_page')
def history(request):

    # 🔒 MOSTRA APENAS INTERAÇÕES DO USUÁRIO LOGADO
    history_queryset = InteractionHistory.objects.filter(
        user=request.user
    ).order_by('-timestamp')

    # Converte para JSON seguro
    history_json = json.dumps([
        {
            "id": item.id,
            "timestamp": item.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "question": item.question,
            "response": item.response,
            "status": item.status,
            "inputType": item.input_type,
            "duration": item.duration,
            "device": item.device,
            "category": item.category,
        }
        for item in history_queryset
    ])

    # ======================
    # 📊 Estatísticas do usuário
    # ======================
    total = history_queryset.count()
    total_success = history_queryset.filter(status="success").count()
    total_error = history_queryset.filter(status="error").count()

    success_rate = (total_success / total * 100) if total > 0 else 0

    audio_count = history_queryset.filter(input_type="audio").count()
    text_count = history_queryset.filter(input_type="text").count()

    avg_audio_duration = (
        history_queryset.filter(input_type="audio").aggregate(avg=Avg("duration"))["avg"]
    )
    avg_audio_duration = round(avg_audio_duration, 2) if avg_audio_duration else 0

    context = {
        "total": total,
        "success_rate": round(success_rate, 1),
        "total_success": total_success,
        "total_error": total_error,
        "audio_count": audio_count,
        "text_count": text_count,
        "avg_audio_duration": avg_audio_duration,
        "history_json": history_json,
    }

    return render(request, "history/history.html", context)

def history_api(request):
    data = list(
        InteractionHistory.objects.values(
            "id",
            "question",
            "response",
            "status",
            "input_type",
            "duration",
            "device",
            "category",
            "timestamp",
            "user_id"
        )
    )

    return JsonResponse(data, safe=False)
