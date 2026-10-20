from django.contrib.auth.models import User
from pathlib import Path
import json
import numpy as np
from django.db import models

def face_image_upload_path(instance, filename):
    username = instance.user.username
    extension = Path(filename).suffix

    return f'faces/{username}{extension}'


class Profile(models.Model):
    ROLE_CHOICES = (
        ('admin', 'Administrador'),
        # Mantemos o valor "user" para preservar os registros existentes.
        ('user', 'Aluno'),
    )

    STATUS_CHOICES = (
        ('active', 'Ativo'),
        ('inactive', 'Inativo'),
    )

    LEARNING_FORMAT_CHOICES = (
        ('text', 'Explicações em texto'),
        ('practical', 'Exemplos práticos'),
        ('visual', 'Imagens ou diagramas'),
        ('audio', 'Áudio'),
        ('exercises', 'Exercícios guiados'),
        ('combined', 'Combinação de formatos'),
    )
    DETAIL_CHOICES = (
        ('brief', 'Breve e direto'),
        ('intermediate', 'Intermediário'),
        ('detailed', 'Detalhado'),
    )
    PACE_CHOICES = (
        ('step_by_step', 'Passo a passo'),
        ('overview', 'Visão geral e aprofundamento'),
    )
    EXPLANATION_STYLE_CHOICES = (
        ('simple', 'Linguagem simples'),
        ('academic', 'Linguagem acadêmica'),
        ('technical', 'Linguagem técnica'),
    )
    EXAMPLES_CHOICES = (
        ('daily', 'Exemplos cotidianos'),
        ('school', 'Exemplos escolares'),
        ('technology', 'Tecnologia e robótica'),
        ('mixed', 'Combinação de exemplos'),
    )
    TONE_CHOICES = (
        ('formal', 'Mais formal'),
        ('casual', 'Mais descontraída'),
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
    
    # Informações educacionais
    preferred_name = models.CharField(max_length=100, blank=True, default='')
    class_level = models.CharField(max_length=100, blank=True, default='')
    institution = models.CharField(max_length=150, blank=True, default='')
    subjects_interest = models.CharField(max_length=500, blank=True, default='')
    learning_topics = models.TextField(blank=True, default='')
    short_term_goals = models.TextField(blank=True, default='')
    skills_to_develop = models.TextField(blank=True, default='')
    deep_dive_topics = models.TextField(blank=True, default='')
    learning_notes = models.TextField(blank=True, default='')
    learning_observations = models.TextField(blank=True, default='')

    # Preferências de aprendizagem
    learning_format = models.CharField(max_length=20, choices=LEARNING_FORMAT_CHOICES, blank=True, default='')
    detail_level = models.CharField(max_length=20, choices=DETAIL_CHOICES, blank=True, default='')
    learning_pace = models.CharField(max_length=20, choices=PACE_CHOICES, blank=True, default='')
    explanation_style = models.CharField(max_length=20, choices=EXPLANATION_STYLE_CHOICES, blank=True, default='')
    examples_preference = models.CharField(max_length=20, choices=EXAMPLES_CHOICES, blank=True, default='')
    preferred_language = models.CharField(max_length=20, default='pt-BR', blank=True)

    # Preferências de interação
    greeting_enabled = models.BooleanField(default=True)
    wants_exercises = models.BooleanField(default=False)
    wants_hints = models.BooleanField(default=False)
    wants_analogies = models.BooleanField(default=False)
    comprehension_questions = models.BooleanField(default=False)
    final_summary = models.BooleanField(default=False)
    numbered_steps = models.BooleanField(default=False)
    response_tone = models.CharField(max_length=20, choices=TONE_CHOICES, default='casual')

    def __str__(self):
        return self.user.get_full_name() or self.user.username
