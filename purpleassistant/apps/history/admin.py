from django.contrib import admin
from .models import InteractionHistory


@admin.register(InteractionHistory)
class InteractionHistoryAdmin(admin.ModelAdmin):

    # Campos exibidos na listagem
    list_display = (
        "id",
        "user",
        "short_question",
        "status",
        "input_type",
        "duration",
        "device",
        "category",
        "timestamp",
    )

    # Campos clicáveis
    list_display_links = ("id", "short_question")

    # Busca
    search_fields = (
        "question",
        "response",
        "device",
        "category",
        "user__username",
    )

    # Filtros laterais
    list_filter = (
        "status",
        "input_type",
        "category",
        "device",
        "timestamp",
    )

    # Ordenação padrão
    ordering = ("-timestamp",)

    # Campos somente leitura no admin
    readonly_fields = ("timestamp",)

    # Organização dos grupos de campos no formulário
    fieldsets = (
        ("Informações da Interação", {
            "fields": ("user", "question", "response", "status")
        }),
        ("Entrada", {
            "fields": ("input_type", "duration")
        }),
        ("Informações do Dispositivo", {
            "fields": ("device", "category")
        }),
        ("Registro", {
            "fields": ("timestamp",),
        }),
    )

    # Método para abreviar perguntas longas
    def short_question(self, obj):
        return obj.question[:40] + ("..." if len(obj.question) > 40 else "")
    
    short_question.short_description = "Pergunta"
