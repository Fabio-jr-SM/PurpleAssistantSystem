from django.shortcuts import render
from django.http import JsonResponse
from .models import DeviceStatus, WifiConfig
import json
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from datetime import timedelta

# Import do sistema de logs
from apps.reportscontent.utils import create_log


# -------------------------------------------------------
# Página inicial da configuração
# -------------------------------------------------------
def networkconfig(request):
    cfg = WifiConfig.objects.first()
    status = DeviceStatus.objects.first()

    create_log(
        type="info",
        source="NetworkConfig",
        message="Página de configuração carregada",
        details=f"SSID atual: {cfg.ssid if cfg else 'Nenhum'}"
    )

    return render(request, "networkconfig/networkconfig.html", {
        "config": cfg,
        "status": status
    })


# -------------------------------------------------------
# ESP32 envia status da conexão (POST /status/update/)
# -------------------------------------------------------
@csrf_exempt
def update_status(request):
    if request.method == "POST":
        data = json.loads(request.body)

        DeviceStatus.objects.update_or_create(
            id=1,
            defaults={
                "ip": data.get("ip"),
                "signal": data.get("signal"),
                "last_seen": timezone.now(),
            }
        )

        '''create_log(
            type="info",
            source="ESP32",
            message="Status recebido do ESP32",
            details=f"IP: {data.get('ip')}, RSSI: {data.get('signal')}"
        )'''

        return JsonResponse({"ok": True})

    return JsonResponse({"error": "invalid method"}, status=400)



# -------------------------------------------------------
# Dashboard solicita status do ESP32
# -------------------------------------------------------

def get_status(request):
    st = DeviceStatus.objects.first()

    if not st:
        create_log(
            type="warning",
            source="NetworkConfig",
            message="Dashboard solicitou status, mas ESP32 não enviou nada ainda"
        )
        return JsonResponse({"status": "unknown"})

    now = timezone.now()

    # Se passaram mais de 10 segundos sem o ESP reportar → offline
    if st.last_seen and now - st.last_seen <= timedelta(seconds=10):
        real_status = "online"
    else:
        real_status = "offline"

    '''create_log(
        type="info",
        source="NetworkConfig",
        message="Dashboard carregou status do ESP32",
        details=f"Status calculado: {real_status}, IP: {st.ip}, Sinal: {st.signal}, Último report: {st.last_seen}"
    )'''

    return JsonResponse({
        "status": real_status,
        "ip": st.ip,
        "signal": st.signal,
        "last_seen": st.last_seen.strftime("%Y-%m-%d %H:%M:%S") if st.last_seen else None
    })
