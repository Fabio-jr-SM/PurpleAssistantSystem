from .models import SystemLog

def create_log(type, source, message, details=""):
    SystemLog.objects.create(
        type=type,
        source=source,
        message=message,
        details=details
    )
