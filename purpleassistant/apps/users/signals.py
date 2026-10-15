from django.contrib.auth.signals import user_logged_in
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.reportscontent.utils import create_log
from .models import Profile


@receiver(post_save, sender=User)
def ensure_profile(sender, instance, created, **kwargs):
    Profile.objects.get_or_create(user=instance)

@receiver(user_logged_in)
def log_login(sender, user, request, **kwargs):
    create_log(
        type="info",
        source="Django",
        message=f"Usuário '{user.username}' fez login no sistema.",
        details=f"IP: {request.META.get('REMOTE_ADDR')}"
    )
