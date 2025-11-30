from django.db import models

class WifiConfig(models.Model):
    ssid = models.CharField(max_length=100)
    password = models.CharField(max_length=100)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.ssid

class DeviceStatus(models.Model):
    status = models.CharField(max_length=50)
    ip = models.CharField(max_length=50, null=True, blank=True)
    signal = models.CharField(max_length=50, null=True, blank=True)
    last_seen = models.DateTimeField(auto_now=True) 
