from django.db import models
from django.contrib.auth.models import User
from pathlib import Path
import json
import numpy as np

def face_image_upload_path(instance, filename):
    username = instance.user.username
    extension = Path(filename).suffix

    return f'faces/{username}{extension}'

class Profile(models.Model):
    ROLE_CHOICES = (
        ('admin', 'Administrador'),
        ('user', 'Usuário'),
    )

    STATUS_CHOICES = (
        ('active', 'Ativo'),
        ('inactive', 'Inativo'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='user')
    department = models.CharField(max_length=50, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    face_image = models.ImageField(
        upload_to=face_image_upload_path,
        blank=True,
        null=True
    )
    face_embedding = models.TextField(blank=True, null=True)

    def set_face_embedding(self, embedding_array):
        self.face_embedding = json.dumps([float(v) for v in embedding_array])

    def get_face_embedding(self):
        if not self.face_embedding:
            return None
        return np.array(json.loads(self.face_embedding))
    
    def __str__(self):
        return self.user.get_full_name() or self.user.username
