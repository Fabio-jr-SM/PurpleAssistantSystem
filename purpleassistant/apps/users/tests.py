from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from apps.assistantapi.services.chat_service import _personalization_instructions
from .forms import ProfileForm


class ProfileFeatureTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="aluno@example.com",
            password="senha-segura",
            first_name="João",
            last_name="Aluno",
        )
        self.profile = self.user.profile

    def test_student_form_contains_educational_fields(self):
        form = ProfileForm(self.user, instance=self.profile)
        self.assertIn("learning_format", form.fields)
        self.assertIn("greeting_enabled", form.fields)

    def test_profile_page_renders_for_authenticated_user(self):
        self.client.login(username=self.user.username, password="senha-segura")
        response = self.client.get(reverse("users:profile"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Meu perfil")

    def test_profile_is_saved_for_authenticated_user(self):
        self.client.login(username=self.user.username, password="senha-segura")
        response = self.client.post(
            reverse("users:profile"),
            {
                "full_name": "João Aluno",
                "preferred_name": "Jota",
                "greeting_enabled": "",
                "learning_format": "practical",
                "detail_level": "brief",
                "learning_pace": "step_by_step",
                "explanation_style": "simple",
                "examples_preference": "technology",
                "preferred_language": "pt-BR",
                "response_tone": "casual",
            },
        )
        self.assertRedirects(response, reverse("users:profile"))
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.preferred_name, "Jota")
        self.assertFalse(self.profile.greeting_enabled)

    def test_teacher_can_view_and_save_institution(self):
        self.profile.role = "teacher"
        self.profile.save(update_fields=["role"])
        self.client.login(username=self.user.username, password="senha-segura")

        page = self.client.get(reverse("users:profile"))
        self.assertContains(page, "Instituição de ensino")
        self.assertContains(page, "Use o nome da instituição associado aos perfis dos alunos.")
        self.assertNotContains(page, "Turma ou série")

        response = self.client.post(
            reverse("users:profile"),
            {
                "full_name": "João Aluno",
                "preferred_name": "Prof. João",
                "institution": "Escola Central",
                "response_tone": "casual",
                "preferred_language": "pt-BR",
            },
        )

        self.assertRedirects(response, reverse("users:profile"))
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.institution, "Escola Central")

    @patch("apps.users.views.generate_audio")
    @patch("apps.users.views.create_log")
    def test_login_persists_disabled_greeting(self, create_log, generate_audio):
        response = self.client.post(
            reverse("users:login_page"),
            {
                "username": self.user.username,
                "password": "senha-segura",
                "greeting_preference_touched": "1",
            },
        )
        self.assertRedirects(response, reverse("dashboard:dashboard"))
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.greeting_enabled)
        self.assertEqual(response.cookies["greeting_enabled"].value, "0")
        generate_audio.assert_not_called()

    def test_admin_form_does_not_expose_student_fields(self):
        admin = User.objects.create_superuser(
            username="admin@example.com", password="senha-segura", email="admin@example.com"
        )
        form = ProfileForm(admin, instance=admin.profile)
        self.assertNotIn("class_level", form.fields)
        self.assertIn("greeting_enabled", form.fields)

    def test_preferences_are_transformed_into_backend_context(self):
        self.profile.learning_format = "practical"
        self.profile.detail_level = "brief"
        self.profile.numbered_steps = True
        self.profile.save()
        context = _personalization_instructions(self.user)
        self.assertIn("Exemplos práticos", context)
        self.assertIn("Breve e direto", context)
        self.assertIn("etapas numeradas", context)


class UserCreationFlowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="gestor@example.com",
            password="senha-segura",
        )
        self.admin.profile.role = "admin"
        self.admin.profile.save()
        self.client.login(username=self.admin.username, password="senha-segura")

    def test_create_user_updates_profile_created_by_signal(self):
        response = self.client.post(
            reverse("users:user_create"),
            {
                "name": "Novo Aluno",
                "email": "novo.aluno@example.com",
                "password": "senha-do-aluno",
                "role": "user",
                "status": "active",
                "department": "Ensino médio",
            },
        )

        self.assertRedirects(response, reverse("users:user_management"))
        created_user = User.objects.get(username="novo.aluno@example.com")
        self.assertEqual(created_user.profile.role, "user")
        self.assertEqual(created_user.profile.get_role_display(), "Aluno")
        self.assertEqual(created_user.profile.department, "Ensino médio")

    def test_create_user_defaults_to_student_and_active(self):
        self.client.post(
            reverse("users:user_create"),
            {
                "name": "Aluno sem seleção",
                "email": "aluno.default@example.com",
                "password": "senha-do-aluno",
            },
        )

        profile = User.objects.get(username="aluno.default@example.com").profile
        self.assertEqual(profile.role, "user")
        self.assertEqual(profile.status, "active")
