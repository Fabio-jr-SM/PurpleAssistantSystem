# apps/history/models.py
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class InteractionHistory(models.Model):
    STATUS_CHOICES = [("success", "Sucesso"), ("error", "Erro")]
    INPUT_CHOICES = [("text", "Texto"), ("audio", "Áudio")]
    CATEGORY_CHOICES = [
        ("Monitoramento","Monitoramento"),
        ("Controle","Controle"),
        ("Configuração","Configuração"),
        ("Automação","Automação"),
        ("Manutenção","Manutenção"),
        ("Relatório","Relatório"),
        ("Geral","Geral"),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,related_name="history")
    question = models.TextField(blank=True)   # permite salvar sem texto
    response = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="success")
    input_type = models.CharField(max_length=10, choices=INPUT_CHOICES, default="text")

    duration = models.FloatField(default=0)  # em segundos
    device = models.CharField(max_length=100, null=True, blank=True)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, null=True, blank=True)
    audio_file = models.FileField(upload_to="history_audio/", null=True, blank=True,max_length=500)  # opcional

    def __str__(self):
        return f"{(self.question or '')[:50]}..."

    class Meta:
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["-timestamp"]),
        ]
