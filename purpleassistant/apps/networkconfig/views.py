from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from datetime import timedelta
import json

from .models import DeviceStatus, WifiConfig
from apps.reportscontent.utils import create_log


# -------------------------------------------------------------------
# Página de configuração de rede (APENAS USUÁRIO LOGADO)
# -------------------------------------------------------------------
@login_required(login_url="users:login_page")
def networkconfig(request):
    cfg = WifiConfig.objects.first()
    status = DeviceStatus.objects.first()

    create_log(
        type="info",
        source="NetworkConfig",
        message="Página de configuração carregada",
        details=f"SSID atual: {cfg.ssid if cfg else 'Nenhum'}",
        user=request.user
    )

    return render(request, "networkconfig/networkconfig.html", {
        "config": cfg,
        "status": status
    })


# -------------------------------------------------------------------
# ESP32 envia status (SEM LOGIN — hardware externo)
# POST /networkconfig/status/update/
# -------------------------------------------------------------------
@csrf_exempt
def update_status(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)

            DeviceStatus.objects.update_or_create(
                id=1,
                defaults={
                    "ip": data.get("ip"),
                    "signal": data.get("signal"),
                    "last_seen": timezone.now(),
                }
            )

            create_log(
                type="info",
                source="ESP32",
                message="Status do dispositivo atualizado",
                details=f"IP: {data.get('ip')} | Sinal: {data.get('signal')}",
            )

            return JsonResponse({"ok": True})

        except Exception as e:
            create_log(
                type="error",
                source="ESP32",
                message="Erro ao atualizar status",
                details=str(e)
            )
            return JsonResponse({"error": "invalid json"}, status=400)

    return JsonResponse({"error": "invalid method"}, status=400)


# -------------------------------------------------------------------
# Dashboard busca status do ESP32 (PRECISA LOGIN)
# GET /networkconfig/status/
# -------------------------------------------------------------------
@login_required(login_url="users:login_page")
def get_status(request):
    st = DeviceStatus.objects.first()

    if not st:
        create_log(
            type="warning",
            source="NetworkConfig",
            message="Dashboard solicitou status, mas ESP32 ainda não reportou",
            user=request.user
        )
        return JsonResponse({"status": "unknown"})

    now = timezone.now()

    # ESP32 é considerado online se reportou nos últimos 10 segundos
    if st.last_seen and (now - st.last_seen) <= timedelta(seconds=10):
        real_status = "online"
    else:
        real_status = "offline"

    # Logs opcionais
    # create_log(
    #     type="info",
    #     source="NetworkConfig",
    #     message="Status consultado pelo Dashboard",
    #     details=f"Status: {real_status}",
    #     user=request.user
    # )

    return JsonResponse({
        "status": real_status,
        "ip": st.ip,
        "signal": st.signal,
        "last_seen": st.last_seen.strftime("%Y-%m-%d %H:%M:%S") if st.last_seen else None
    })


def device_status_api(request):

    create_log("info", "NetworkConfig", "API de status do dispositivo consultada", user=request.user if request.user.is_authenticated else None)

    data = list(
        DeviceStatus.objects.values(
            "status",
            "ip",
            "signal",
            "last_seen"
        )
    )

    return JsonResponse(data, safe=False)
