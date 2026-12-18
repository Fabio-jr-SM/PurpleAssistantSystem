from django import forms

from .models import Profile


class ProfileForm(forms.ModelForm):
    full_name = forms.CharField(
        label='Nome completo',
        required=False,
        widget=forms.TextInput(attrs={'autocomplete': 'name'}),
    )
    email = forms.EmailField(
        label='E-mail',
        disabled=True,
        required=False,
        help_text='O e-mail é gerenciado pela conta de acesso.',
    )

    COMMON_FIELDS = [
        'preferred_name',
        'response_tone',
        'preferred_language',
        'greeting_enabled',
        'comprehension_questions',
        'final_summary',
        'numbered_steps',
    ]
    EDUCATIONAL_FIELDS = [
        'class_level',
        'institution',
        'subjects_interest',
        'learning_format',
        'detail_level',
        'learning_pace',
        'explanation_style',
        'examples_preference',
        'wants_exercises',
        'wants_hints',
        'wants_analogies',
        'learning_topics',
        'short_term_goals',
        'skills_to_develop',
        'deep_dive_topics',
        'learning_notes',
        'learning_observations',
    ]

    class Meta:
        model = Profile
        fields = [
            'preferred_name', 'response_tone', 'preferred_language',
            'greeting_enabled', 'comprehension_questions', 'final_summary',
            'numbered_steps', 'class_level', 'institution', 'subjects_interest',
            'learning_format', 'detail_level', 'learning_pace',
            'explanation_style', 'examples_preference', 'wants_exercises',
            'wants_hints', 'wants_analogies', 'learning_topics',
            'short_term_goals', 'skills_to_develop', 'deep_dive_topics',
            'learning_notes', 'learning_observations',
        ]
        labels = {
            'preferred_name': 'Como prefere ser chamado?',
            'class_level': 'Turma ou série',
            'institution': 'Instituição de ensino',
            'subjects_interest': 'Disciplinas de interesse',
            'learning_format': 'Forma preferida de aprender',
            'detail_level': 'Nível de detalhamento',
            'learning_pace': 'Ritmo da explicação',
            'explanation_style': 'Tipo de linguagem',
            'examples_preference': 'Preferência de exemplos',
            'wants_exercises': 'Quero receber exercícios e perguntas de revisão',
            'wants_hints': 'Quero receber dicas antes da resposta completa',
            'wants_analogies': 'Quero receber analogias e comparações',
            'learning_topics': 'Temas que deseja aprender',
            'short_term_goals': 'Objetivos de curto prazo',
            'skills_to_develop': 'Habilidades que deseja desenvolver',
            'deep_dive_topics': 'Assuntos para aprofundamento',
            'learning_notes': 'Como aprende melhor',
            'learning_observations': 'Observações e necessidades de aprendizagem',
            'response_tone': 'Tom das respostas',
            'preferred_language': 'Idioma preferido',
            'greeting_enabled': 'Mostrar saudação personalizada ao entrar',
            'comprehension_questions': 'Fazer perguntas para verificar compreensão',
            'final_summary': 'Receber um resumo final',
            'numbered_steps': 'Preferir explicações com etapas numeradas',
        }
        widgets = {
            'subjects_interest': forms.TextInput(attrs={'placeholder': 'Ex.: matemática, robótica, história'}),
            'learning_topics': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Quais assuntos você quer estudar?'}),
            'short_term_goals': forms.Textarea(attrs={'rows': 3, 'placeholder': 'O que você pretende alcançar?'}),
            'skills_to_develop': forms.Textarea(attrs={'rows': 3}),
            'deep_dive_topics': forms.Textarea(attrs={'rows': 3}),
            'learning_notes': forms.Textarea(attrs={'rows': 3}),
            'learning_observations': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, user, *args, **kwargs):
        self.user = user
        profile, _ = Profile.objects.get_or_create(user=user)
        kwargs.setdefault('instance', profile)
        super().__init__(*args, **kwargs)

        self.fields['full_name'].initial = user.get_full_name()
        self.fields['email'].initial = user.email
        self.fields['full_name'].widget.attrs.update({'class': 'form-control'})
        self.fields['email'].widget.attrs.update({'class': 'form-control'})

        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')

        for name in self.fields:
            if isinstance(self.fields[name].widget, forms.CheckboxInput):
                self.fields[name].widget.attrs['class'] = 'form-check-input'

        if profile.role == 'teacher' and not user.is_superuser:
            for name in self.EDUCATIONAL_FIELDS:
                if name != 'institution':
                    self.fields.pop(name, None)
        elif not (profile.role == 'user' and not user.is_superuser):
            for name in self.EDUCATIONAL_FIELDS:
                self.fields.pop(name, None)

    def save(self, commit=True):
        profile = super().save(commit=False)
        full_name = self.cleaned_data.get('full_name', '').strip()
        if full_name:
            parts = full_name.split()
            self.user.first_name = parts[0]
            self.user.last_name = ' '.join(parts[1:])

        if commit:
            profile.save()
            self.user.save(update_fields=['first_name', 'last_name'])
        return profile
