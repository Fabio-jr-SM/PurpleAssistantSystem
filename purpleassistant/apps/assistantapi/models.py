from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class ESP32Audio(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True, related_name="esp32_audios")

    text = models.TextField()
    audio_file = models.FileField(upload_to='esp32_audio/',max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    delivered = models.BooleanField(default=False)
    delivered_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Áudio {self.id} - {self.created_at}"
