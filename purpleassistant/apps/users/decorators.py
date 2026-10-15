from django.http import HttpResponseForbidden

def admin_required(view_func):
    def wrapper(request, *args, **kwargs):
        is_admin = request.user.is_superuser or (
            hasattr(request.user, "profile") and request.user.profile.role == "admin"
        )
        if not is_admin:
            return HttpResponseForbidden("Você não tem permissão para acessar esta página.")
        return view_func(request, *args, **kwargs)
    return wrapper
