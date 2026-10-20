from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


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
