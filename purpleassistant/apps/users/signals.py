from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from apps.reportscontent.utils import create_log

@receiver(user_logged_in)
def log_login(sender, user, request, **kwargs):
    create_log(
        type="info",
        source="Django",
        message=f"Usuário '{user.username}' fez login no sistema.",
        details=f"IP: {request.META.get('REMOTE_ADDR')}"
    )
