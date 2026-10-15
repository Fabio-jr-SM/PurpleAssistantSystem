from django.shortcuts import render
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required, user_passes_test
from .models import SystemLog
from .utils import create_log
import csv
import json


# -----------------------------------------------------------
# 🔒 Apenas administradores podem acessar logs do sistema
# -----------------------------------------------------------
def is_admin(user):
    return hasattr(user, "profile") and user.profile.role == "admin"


@login_required(login_url="users:login_page")
@user_passes_test(is_admin, login_url="users:login_page")
def reportscontent(request):

    create_log("info", "ReportsContent", "Página de logs carregada", user=request.user)

    logs = SystemLog.objects.all().order_by("-timestamp")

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


# -----------------------------------------------------------
# EXPORTAR CSV (apenas admin)
# -----------------------------------------------------------
@login_required(login_url="users:login_page")
@user_passes_test(is_admin, login_url="users:login_page")
def export_csv(request):
    create_log("info", "ReportsContent", "Exportação de logs em CSV iniciada", user=request.user)
    logs = SystemLog.objects.all().order_by("-timestamp")

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = "attachment; filename=system_logs.csv"

    writer = csv.writer(response)
    writer.writerow(["ID", "Data", "Tipo", "Fonte", "Mensagem", "Detalhes"])

    for log in logs:
        writer.writerow([
            log.id,
            log.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            log.type,
            log.source,
            log.message,
            log.details or "",
        ])

    return response


# -----------------------------------------------------------
# EXPORTAR PDF (apenas admin)
# -----------------------------------------------------------
@login_required(login_url="users:login_page")
@user_passes_test(is_admin, login_url="users:login_page")
def export_pdf(request):
    create_log("info", "ReportsContent", "Exportação de logs em PDF solicitada", user=request.user)
    # estrutura padrão para depois implementar o PDF real
    response = HttpResponse("PDF em construção...", content_type="text/plain")
    response["Content-Disposition"] = "attachment; filename=logs.pdf"
    return response
