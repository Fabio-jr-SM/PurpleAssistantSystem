from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import SystemLog
import json

@login_required(login_url='users:login_page')
def reportscontent(request):

    logs = SystemLog.objects.all()

    logs_json = json.dumps([
        {
            "id": log.id,
            "timestamp": log.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "type": log.type,
            "source": log.source,
            "message": log.message,
            "details": log.details or ""
        }
        for log in logs
    ])

    context = {
        "logs_json": logs_json,
        "total_logs": logs.count(),
        "error_logs": logs.filter(type="error").count(),
        "warning_logs": logs.filter(type="warning").count(),
        "info_logs": logs.filter(type="info").count(),
    }

    return render(request, "reportscontent/reportscontent.html", context)


def export_csv(request):
    # gera CSV real aqui
    pass

def export_pdf(request):
    # gera PDF real aqui
    pass
