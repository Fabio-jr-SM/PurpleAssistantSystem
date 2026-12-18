from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpResponseForbidden
from .models import Profile
from .decorators import admin_required
from django.db import IntegrityError
from django.http import JsonResponse
from django.conf import settings
from django.db import transaction
from apps.reportscontent.utils import create_log
from apps.assistantapi.services.tts_service import generate_audio
from apps.assistantapi.models import ESP32Audio
from apps.assistantapi.services.esp32_service import dispatch_audio_to_esp32
from .forms import ProfileForm


# LOGIN
def login_page(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        if not username or not password:
            create_log("warning", "Users", "Tentativa de login sem credenciais completas", "login_page/")
            messages.error(request, "Preencha todos os campos.")
            return redirect("users:login_page")

        user = authenticate(request, username=username, password=password)

        if user is None:
            create_log("warning", "Users", "Falha de autenticação", f"Usuário informado: {username}")
            messages.error(request, "Usuário ou senha incorretos.")
            return redirect("users:login_page")

        if not user.is_active:
            create_log("warning", "Users", "Login bloqueado para usuário inativo", f"Usuário: {username}")
            messages.error(request, "Seu usuário está inativo. Contate o administrador.")
            return redirect("users:login_page")

        login(request, user)
        create_log("info", "Users", "Login realizado com sucesso", user=user)

        profile, _ = Profile.objects.get_or_create(user=user)
        if request.POST.get("greeting_preference_touched") == "1":
            profile.greeting_enabled = request.POST.get("greeting_enabled") == "on"
            profile.save(update_fields=["greeting_enabled"])
        request.session.pop("welcome_audio_url", None)
        request.session.pop("welcome_message", None)

        if profile.greeting_enabled:
            display_name = (profile.preferred_name or user.get_full_name() or user.username).strip()
            welcome_text = (
                f"Olá, {display_name}. Seja bem-vinda de volta ao PurpleAssistant. "
                "Estou pronta para conversar com você. O que você gostaria de fazer hoje?"
            )

            try:
                welcome_audio = generate_audio(welcome_text)
                if welcome_audio:
                    relative_audio = welcome_audio.removeprefix("media/")
                    audio_record = ESP32Audio.objects.create(
                        user=user,
                        text=welcome_text,
                        audio_file=relative_audio,
                    )
                    dispatch_audio_to_esp32(audio_record.id, audio_record.audio_file.name)
                    create_log(
                        "info",
                        "ESP32",
                        "Saudação de login enfileirada para o dispositivo",
                        f"Arquivo: {relative_audio}",
                        user,
                    )
                    request.session["welcome_audio_url"] = request.build_absolute_uri(
                        f"{settings.MEDIA_URL}{relative_audio}"
                    )
                    request.session["welcome_message"] = welcome_text
                else:
                    create_log(
                        "warning",
                        "Users",
                        "Login concluído, mas a saudação não foi gerada",
                        user=user,
                    )
            except Exception as error:
                create_log(
                    "error",
                    "Users",
                    "Erro ao gerar saudação de login",
                    str(error),
                    user,
                )

        response = redirect("dashboard:dashboard")
        response.set_cookie(
            "greeting_enabled",
            "1" if profile.greeting_enabled else "0",
            max_age=60 * 60 * 24 * 365,
            samesite="Lax",
        )
        return response

    greeting_cookie = request.COOKIES.get("greeting_enabled")
    greeting_enabled = greeting_cookie != "0"
    return render(
        request,
        "users/auth/login_page.html",
        {"greeting_enabled": greeting_enabled},
    )


# LOGOUT
def logout_view(request):
    create_log("info", "Users", "Logout realizado", user=request.user if request.user.is_authenticated else None)
    greeting_enabled = getattr(getattr(request.user, "profile", None), "greeting_enabled", True)
    logout(request)
    response = redirect("users:login_page")
    response.set_cookie(
        "greeting_enabled",
        "1" if greeting_enabled else "0",
        max_age=60 * 60 * 24 * 365,
        samesite="Lax",
    )
    return response


@login_required(login_url="users:login_page")
def profile_view(request):
    """Exibe e salva o perfil da própria conta autenticada."""
    profile, _ = Profile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = ProfileForm(request.user, request.POST, instance=profile)
        if form.is_valid():
            form.save()
            create_log("info", "Users", "Perfil pessoal atualizado", user=request.user)
            messages.success(request, "Suas preferências foram salvas com sucesso.")
            return redirect("users:profile")
        create_log("warning", "Users", "Falha de validação ao atualizar perfil", user=request.user)
    else:
        form = ProfileForm(request.user, instance=profile)

    is_student = profile.role == "user" and not request.user.is_superuser
    is_teacher = profile.role == "teacher" and not request.user.is_superuser
    if is_student:
        completion_fields = [
            profile.preferred_name,
            profile.class_level,
            profile.institution,
            profile.subjects_interest,
            profile.learning_format,
        ]
    elif is_teacher:
        completion_fields = [profile.preferred_name, profile.institution]
    else:
        completion_fields = [profile.preferred_name]
    completion = round(sum(bool(value) for value in completion_fields) / len(completion_fields) * 100)

    return render(request, "users/profile.html", {
        "form": form,
        "profile": profile,
        "is_student": is_student,
        "is_teacher": is_teacher,
        "profile_completion": completion,
    })


# PAINEL ADMINISTRATIVO
@login_required
@admin_required
def user_management(request):
    users = User.objects.select_related("profile").all()

    return render(request, "users/admin/user_management.html", {
        "users": users,
        "total_users": users.count(),
        "active_users": users.filter(is_active=True).count(),
        "admin_users": users.filter(profile__role="admin").count(),
    })


# CRIAR USUÁRIO
@login_required
@admin_required
def user_create(request):

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password")
        role = request.POST.get("role") or "user"
        department = request.POST.get("department", "").strip()
        status = request.POST.get("status") or "active"

        # Pega a imagem enviada pelo formulário
        face_image = request.FILES.get("face_image")

        if not all([name, email, password]):
            create_log("warning", "Users", "Criação de usuário sem campos obrigatórios", user=request.user)
            messages.error(request, "Preencha todos os campos obrigatórios.")
            return redirect("users:user_management")

        valid_roles = {choice[0] for choice in Profile.ROLE_CHOICES}
        valid_statuses = {choice[0] for choice in Profile.STATUS_CHOICES}
        if role not in valid_roles or status not in valid_statuses:
            messages.error(request, "A função ou o status informado é inválido.")
            return redirect("users:user_management")

        try:
            user = User.objects.create_user(
                username=email,
                first_name=name,
                email=email,
                password=password,
                is_active=(status == "active")
            )

        except IntegrityError:
            create_log("warning", "Users", "Tentativa de criar usuário duplicado", f"E-mail: {email}", request.user)
            messages.error(request, "Já existe um usuário com este e-mail.")
            return redirect("users:user_management")

        # O sinal post_save de User já cria o Profile. Atualize o registro
        # existente para evitar violação do OneToOneField durante o cadastro.
        profile, _ = Profile.objects.update_or_create(
            user=user,
            defaults={
                "role": role,
                "department": department,
                "status": status,
            },
        )

        # A imagem é salva depois da criação do usuário. Assim, o arquivo é
        # tratado pelo ImageField e o sinal de Profile pode gerar o embedding
        # sem tentar inserir um segundo perfil.
        if face_image:
            profile.face_image = face_image
            profile.face_embedding = None
            profile.save()

        messages.success(request, "Usuário criado com sucesso!")
        return redirect("users:user_management")

    return redirect("users:user_management")

     


# EXCLUIR USUÁRIO
@login_required
@admin_required
def user_delete(request):
    if request.method == "POST":
        user_id = request.POST.get("user_id")

        if request.user.id == int(user_id):
            create_log("warning", "Users", "Tentativa de excluir o próprio usuário", user=request.user)
            messages.error(request, "Você não pode deletar a si mesmo.")
            return redirect("users:user_management")

        user = get_object_or_404(User, id=user_id)
        deleted_username = user.username
        user.delete()
        create_log("info", "Users", "Usuário excluído com sucesso", f"Usuário: {deleted_username}", request.user)
        messages.success(request, "Usuário deletado com sucesso!")

    return redirect("users:user_management")


# ATIVAR/DESATIVAR USUÁRIO
@login_required
@admin_required
def user_toggle_status(request, user_id):
    user = get_object_or_404(User, id=user_id)

    if request.user.id == user.id:
        create_log("warning", "Users", "Tentativa de alterar o próprio status", user=request.user)
        messages.error(request, "Você não pode desativar a si mesmo.")
        return redirect("users:user_management")

    if request.method == "POST":
        user.is_active = "is_active" in request.POST
        user.save()
        create_log("info", "Users", "Status de usuário alterado", f"Usuário: {user.username} | Ativo: {user.is_active}", request.user)

    return redirect("users:user_management")


# EDITAR USUÁRIO
@login_required
@admin_required
def user_edit(request, user_id):
    user = get_object_or_404(User, id=user_id)
    profile = user.profile

    if request.method == "POST":
        user.first_name = request.POST.get("name")
        user.email = request.POST.get("email")
        if user.id != request.user.id:
            profile.role = request.POST.get("role")
        profile.department = request.POST.get("department")

        # Ativo / Inativo
        status = request.POST.get("status")
        user.is_active = (status == "active")

        password = request.POST.get("password")
        if password:
            user.set_password(password)

        user.save()
        profile.save()

        create_log("info", "Users", "Usuário atualizado com sucesso", f"Usuário: {user.username}", request.user)

        messages.success(request, "Usuário atualizado!")
        return redirect("users:user_management")

    return redirect("users:user_management")


def users_api(request):
    data = list(
        User.objects.values(
            "id",
            "username",
            "email",
            "is_active",
            "date_joined",
            "last_login"
        )
    )

    return JsonResponse(data, safe=False)
