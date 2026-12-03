from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from apps.history.models import InteractionHistory


class DashboardRoleTests(TestCase):
    def test_student_dashboard_hides_admin_and_device_information(self):
        user = User.objects.create_user("student@example.com", password="password")
        user.profile.role = "user"
        user.profile.save()
        self.client.login(username="student@example.com", password="password")

        response = self.client.get(reverse("dashboard:dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Seu painel de aprendizagem")
        self.assertNotContains(response, "Logs registrados")
        self.assertNotContains(response, "Dispositivo ESP32")
        self.assertNotContains(response, "Rede Wi-Fi")

    def test_admin_dashboard_keeps_system_information(self):
        user = User.objects.create_user("admin@example.com", password="password")
        user.profile.role = "admin"
        user.profile.save()
        self.client.login(username="admin@example.com", password="password")

        response = self.client.get(reverse("dashboard:dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Logs registrados")
        self.assertContains(response, "Dispositivo ESP32")

    def test_teacher_dashboard_shows_aggregates_without_student_conversation_content(self):
        teacher = User.objects.create_user("teacher@example.com", password="password")
        teacher.profile.role = "teacher"
        teacher.profile.institution = "Escola Roxa"
        teacher.profile.preferred_name = "Carlos Almeida"
        teacher.profile.save()

        student = User.objects.create_user("student@example.com", password="password")
        student.profile.role = "user"
        student.profile.institution = "Escola Roxa"
        student.profile.class_level = "DS-2A"
        student.profile.learning_topics = "Força resultante"
        student.profile.save()
        InteractionHistory.objects.create(
            user=student,
            question="student private question",
            response="student private response",
            status="success",
        )

        outside_student = User.objects.create_user("outside@example.com", password="password")
        outside_student.profile.role = "user"
        outside_student.profile.institution = "Outra escola"
        outside_student.profile.class_level = "DS-2A"
        outside_student.profile.save()
        InteractionHistory.objects.create(
            user=outside_student,
            question="outside private question",
            response="outside private response",
            status="success",
        )

        self.client.login(username="teacher@example.com", password="password")
        response = self.client.get(reverse("dashboard:dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Olá, Prof. Carlos Almeida")
        self.assertContains(response, "DS-2A")
        self.assertContains(response, "Força resultante")
        self.assertContains(response, "1 aluno ativo")
        self.assertNotContains(response, "student private question")
        self.assertNotContains(response, "student private response")
        self.assertNotContains(response, "outside private question")
        self.assertNotContains(response, "outside private response")
