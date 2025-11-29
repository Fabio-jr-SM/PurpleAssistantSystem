from django.shortcuts import render
from django.http import JsonResponse
from .models import WifiConfig
import json

def networkconfig(request):
    cfg = WifiConfig.objects.first()
    return render(request, "networkconfig/networkconfig.html", {
        "config": cfg
    })

def save_wifi(request):
    if request.method == "POST":
        data = json.loads(request.body)

        ssid = data.get("ssid")
        password = data.get("password")

        cfg, created = WifiConfig.objects.get_or_create(id=1)
        cfg.ssid = ssid
        cfg.password = password
        cfg.save()

        return JsonResponse({"status": "ok"})
    
    return JsonResponse({"error": "invalid method"}, status=400)

def get_wifi(request):
    cfg = WifiConfig.objects.first()

    if cfg is None:
        return JsonResponse({"error": "no_config"}, status=404)

    return JsonResponse({
        "ssid": cfg.ssid,
        "password": cfg.password
    })


def clear_wifi(request):
    cfg = WifiConfig.objects.first()
    if cfg:
        cfg.delete()
    return JsonResponse({"status": "ok"})


def update_status(request):
    if request.method == "POST":
        data = json.loads(request.body)

        status = data.get("status")
        ip = data.get("ip")
        signal = data.get("signal")

        # Salvar status em cache ou banco
        from .models import DeviceStatus
        DeviceStatus.objects.update_or_create(
            id=1,
            defaults={
                "status": status,
                "ip": ip,
                "signal": signal,
            }
        )

        return JsonResponse({"ok": True})
    
    return JsonResponse({"error": "invalid method"}, status=400)