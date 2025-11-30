from django.shortcuts import render
from django.http import JsonResponse
from .models import DeviceStatus, WifiConfig
import json
from django.views.decorators.csrf import csrf_exempt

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
# Salvar nova rede enviada pelo painel
# -------------------------------------------------------
def save_wifi(request):
    if request.method == "POST":
        data = json.loads(request.body)

        ssid = data.get("ssid")
        password = data.get("password")

        cfg, created = WifiConfig.objects.get_or_create(id=1)
        cfg.ssid = ssid
        cfg.password = password
        cfg.save()

        create_log(
            type="info",
            source="NetworkConfig",
            message="WiFi salvo com sucesso",
            details=f"SSID: {ssid}"
        )

        return JsonResponse({"status": "ok"})

    create_log(
        type="error",
        source="NetworkConfig",
        message="Método inválido ao salvar WiFi",
        details=request.method
    )

    return JsonResponse({"error": "invalid method"}, status=400)


# -------------------------------------------------------
# ESP32 solicita SSID e senha (GET /get/)
# -------------------------------------------------------
def get_wifi(request):
    cfg = WifiConfig.objects.first()

    if cfg is None:
        create_log(
            type="warning",
            source="NetworkConfig",
            message="ESP32 tentou obter WiFi, mas não existe configuração"
        )
        return JsonResponse({"error": "no_config"}, status=404)

    create_log(
        type="info",
        source="NetworkConfig",
        message="ESP32 solicitou credenciais WiFi",
        details=f"SSID enviado: {cfg.ssid}"
    )

    return JsonResponse({
        "ssid": cfg.ssid,
        "password": cfg.password
    })


# -------------------------------------------------------
# Limpar WiFi configurado
# -------------------------------------------------------
def clear_wifi(request):
    WifiConfig.objects.all().delete()

    create_log(
        type="warning",
        source="NetworkConfig",
        message="Configurações WiFi apagadas",
        details="WiFiConfig deletado via painel"
    )

    return JsonResponse({"status": "ok"})


# -------------------------------------------------------
# ESP32 envia status da conexão (POST /status/update/)
# -------------------------------------------------------
@csrf_exempt
def update_status(request):
    if request.method == "POST":
        data = json.loads(request.body)

        status = data.get("status")
        ip = data.get("ip")
        signal = data.get("signal")

        DeviceStatus.objects.update_or_create(
            id=1,
            defaults={
                "status": status,
                "ip": ip,
                "signal": signal,
            }
        )

        create_log(
            type="info",
            source="ESP32",
            message="Status do ESP32 atualizado",
            details=f"Status:{status}, IP:{ip}, Sinal:{signal}"
        )

        return JsonResponse({"ok": True})

    create_log(
        type="error",
        source="NetworkConfig",
        message="Método inválido ao atualizar status",
        details=request.method
    )

    return JsonResponse({"error": "invalid method"}, status=400)


# -------------------------------------------------------
# Dashboard solicita status do ESP32
# -------------------------------------------------------
def get_status(request):
    status = DeviceStatus.objects.first()

    if not status:
        create_log(
            type="warning",
            source="NetworkConfig",
            message="Dashboard solicitou status, mas ESP32 não enviou nada ainda"
        )
        return JsonResponse({"status": "unknown"})

    cfg = WifiConfig.objects.first()

    create_log(
        type="info",
        source="NetworkConfig",
        message="Dashboard carregou status do ESP32",
        details=f"Status:{status.status}, IP:{status.ip}"
    )

    return JsonResponse({
        "status": status.status,
        "ip": status.ip,
        "signal": status.signal,
        "ssid": cfg.ssid if cfg else None
    })
