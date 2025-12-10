from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class SystemLog(models.Model):
    LOG_TYPES = [
        ("error", "Erro"),
        ("warning", "Aviso"),
        ("info", "Informação"),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="system_logs")

    type = models.CharField(max_length=10, choices=LOG_TYPES)
    source = models.CharField(max_length=50)
    message = models.CharField(max_length=255)
    details = models.TextField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self):
        return f"[{self.type.upper()}] {self.message}"
