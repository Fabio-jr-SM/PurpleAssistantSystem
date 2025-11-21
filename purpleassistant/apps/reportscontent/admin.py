from django.contrib import admin
from .models import SystemLog

@admin.register(SystemLog)
class SystemLogAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "type", "source", "message")
    list_filter = ("type", "source", "timestamp")
    search_fields = ("message", "details", "source")
    ordering = ("-timestamp",)
