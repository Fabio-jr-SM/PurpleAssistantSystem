# user/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User


@receiver(post_save, sender=User)
def gerar_embedding_ao_salvar(sender, instance, created, **kwargs):
    if instance.face_image and not instance.face_embedding:
        from reconhecimento.services import gerar_embedding

        try:
            embedding = gerar_embedding(instance.face_image.path)
            instance.set_face_embedding(embedding)
            instance.save(update_fields=['face_embedding'])
        except ValueError:
             print(f"[FACE] Nenhum rosto detectado na foto de {instance.user.username}")
        except Exception as e:
            print(f"[FACE] Erro ao gerar embedding de {instance.user.username}: {e}") # nenhum rosto detectado na foto, trate como preferir