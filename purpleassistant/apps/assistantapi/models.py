from django.db import models

class ESP32Audio(models.Model):
    text = models.TextField()
    audio_file = models.FileField(upload_to='esp32_audio/')
    created_at = models.DateTimeField(auto_now_add=True)

    delivered = models.BooleanField(default=False)
    delivered_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Áudio {self.id} - {self.created_at}"
