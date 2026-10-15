from collections import OrderedDict
from datetime import timedelta

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from apps.history.models import InteractionHistory
from apps.reportscontent.utils import create_log

@login_required(login_url="users:login_page")
def talk(request):
    create_log("info", "Talk", "Tela de conversas carregada", user=request.user)
    all_history = list(
        InteractionHistory.objects.filter(user=request.user)
        .order_by("timestamp")
    )

    grouped_history = OrderedDict()
    today = timezone.localdate()
    yesterday = today - timedelta(days=1)

    for interaction in all_history:
        interaction_date = interaction.timestamp.date()
        if interaction_date == today:
            label = "Hoje"
        elif interaction_date == yesterday:
            label = "Ontem"
        else:
            label = interaction_date.strftime("%d/%m/%Y")

        grouped_history.setdefault(
            interaction_date,
            {"label": label, "items": []},
        )["items"].append(interaction)

    for group in grouped_history.values():
        group["items"].reverse()

    return render(
        request,
        "talk/talk.html",
        {
            "conversation_groups": list(grouped_history.values())[::-1],
            "conversation_count": len(all_history),
            "all_history": all_history,
        },
    )
