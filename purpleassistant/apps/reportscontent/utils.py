from .models import SystemLog


def create_log(type, source, message, details="", user=None):
    SystemLog.objects.create(
        user=user,
        type=type,
        source=source,
        message=message,
        details=details
    )
