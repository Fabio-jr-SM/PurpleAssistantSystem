from django.db import models

class SystemLog(models.Model):
    LOG_TYPES = [
        ("error", "Erro"),
        ("warning", "Aviso"),
        ("info", "Informação"),
    ]

    type = models.CharField(max_length=10, choices=LOG_TYPES)
    source = models.CharField(max_length=50)
    message = models.CharField(max_length=255)
    details = models.TextField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self):
        return f"[{self.type.upper()}] {self.message}"
