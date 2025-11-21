from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import InteractionHistory
from django.db.models import Avg, Count
from django.core import serializers
import json


@login_required(login_url='users:login_page')
def history(request):
    history = InteractionHistory.objects.all().order_by('-timestamp')

    # convert queryset to JSON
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
        for item in history
    ])

    total = InteractionHistory.objects.count()
    total_success = InteractionHistory.objects.filter(status="success").count()
    total_error = InteractionHistory.objects.filter(status="error").count()

    # porcentagem de sucesso
    success_rate = (total_success / total * 100) if total > 0 else 0

    # textos vs áudios
    audio_count = InteractionHistory.objects.filter(input_type="audio").count()
    text_count = InteractionHistory.objects.filter(input_type="text").count()

    # média de duração de áudios
    avg_audio_duration = (
        InteractionHistory.objects.filter(input_type="audio").aggregate(avg=Avg("duration"))["avg"]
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

    return render(request, "history/history.html", {
        "history_json":history_json,
        "total": total,
        "success_rate": round(success_rate, 1),
        "total_success": total_success,
        "total_error": total_error,
        "audio_count": audio_count,
        "text_count": text_count,
        "avg_audio_duration": avg_audio_duration
    })



