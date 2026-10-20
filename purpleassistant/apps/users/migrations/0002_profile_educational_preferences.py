from django.conf import settings
from django.db import migrations, models


def create_missing_profiles(apps, schema_editor):
    User = apps.get_model(*settings.AUTH_USER_MODEL.split('.', 1))
    Profile = apps.get_model('users', 'Profile')
    for user in User.objects.all().iterator():
        Profile.objects.get_or_create(user_id=user.pk)


class Migration(migrations.Migration):
    dependencies = [
        ('users', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='profile',
            name='role',
            field=models.CharField(
                choices=[('admin', 'Administrador'), ('user', 'Aluno')],
                default='user',
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name='profile', name='preferred_name',
            field=models.CharField(blank=True, default='', max_length=100),
        ),
        migrations.AddField(
            model_name='profile', name='class_level',
            field=models.CharField(blank=True, default='', max_length=100),
        ),
        migrations.AddField(
            model_name='profile', name='institution',
            field=models.CharField(blank=True, default='', max_length=150),
        ),
        migrations.AddField(
            model_name='profile', name='subjects_interest',
            field=models.CharField(blank=True, default='', max_length=500),
        ),
        migrations.AddField(
            model_name='profile', name='learning_topics',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='profile', name='short_term_goals',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='profile', name='skills_to_develop',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='profile', name='deep_dive_topics',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='profile', name='learning_notes',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='profile', name='learning_observations',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='profile', name='learning_format',
            field=models.CharField(blank=True, default='', max_length=20),
        ),
        migrations.AddField(
            model_name='profile', name='detail_level',
            field=models.CharField(blank=True, default='', max_length=20),
        ),
        migrations.AddField(
            model_name='profile', name='learning_pace',
            field=models.CharField(blank=True, default='', max_length=20),
        ),
        migrations.AddField(
            model_name='profile', name='explanation_style',
            field=models.CharField(blank=True, default='', max_length=20),
        ),
        migrations.AddField(
            model_name='profile', name='examples_preference',
            field=models.CharField(blank=True, default='', max_length=20),
        ),
        migrations.AddField(
            model_name='profile', name='preferred_language',
            field=models.CharField(blank=True, default='pt-BR', max_length=20),
        ),
        migrations.AddField(
            model_name='profile', name='greeting_enabled',
            field=models.BooleanField(default=True),
        ),
        migrations.AddField(
            model_name='profile', name='wants_exercises',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='profile', name='wants_hints',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='profile', name='wants_analogies',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='profile', name='comprehension_questions',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='profile', name='final_summary',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='profile', name='numbered_steps',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='profile', name='response_tone',
            field=models.CharField(default='casual', max_length=20),
        ),
        migrations.RunPython(create_missing_profiles, migrations.RunPython.noop),
    ]
