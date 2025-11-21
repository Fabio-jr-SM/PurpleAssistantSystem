from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class InteractionHistory(models.Model):
    STATUS_CHOICES = [
        ("success", "Sucesso"),
        ("error", "Erro"),
    ]

    INPUT_CHOICES = [
        ("text", "Texto"),
        ("audio", "Áudio"),
    ]

    CATEGORY_CHOICES = [
        ("Monitoramento", "Monitoramento"),
        ("Controle", "Controle"),
        ("Configuração", "Configuração"),
        ("Automação", "Automação"),
        ("Manutenção", "Manutenção"),
        ("Relatório", "Relatório"),
    ]

    # Usuário logado que enviou a pergunta
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    # Dados principais
    question = models.TextField()
    response = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    # Classificações / status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="success")
    input_type = models.CharField(max_length=10, choices=INPUT_CHOICES, default="text")
    
    # Metadados adicionais
    duration = models.FloatField(default=0)  # duração do áudio
    device = models.CharField(max_length=100, null=True, blank=True)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, null=True, blank=True)

    def __str__(self):
        return f"{self.question[:50]}..."

    class Meta:
        ordering = ["-timestamp"]
