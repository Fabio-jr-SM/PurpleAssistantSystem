# apps/users/signals.py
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


@receiver(post_save, sender=Profile)
def gerar_embedding_ao_salvar(sender, instance, created, **kwargs):
    if instance.face_image and not instance.face_embedding:
        from apps.reconhecimento.services import gerar_embedding

        try:
            embedding = gerar_embedding(instance.face_image.path)
            instance.set_face_embedding(embedding)
            instance.save(update_fields=['face_embedding'])
        except ValueError:
            print(f"Nenhum rosto detectado na foto de {instance.user.get_full_name()}")