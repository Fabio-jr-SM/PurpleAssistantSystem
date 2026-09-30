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


# LOGIN
def login_page(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        if not username or not password:
            messages.error(request, "Preencha todos os campos.")
            return redirect("users:login_page")

        user = authenticate(request, username=username, password=password)

        if user is None:
            messages.error(request, "Usuário ou senha incorretos.")
            return redirect("users:login_page")

        if not user.is_active:
            messages.error(request, "Seu usuário está inativo. Contate o administrador.")
            return redirect("users:login_page")

        login(request, user)
        return redirect("dashboard:dashboard")

    return render(request, "users/auth/login_page.html")


# LOGOUT
def logout_view(request):
    logout(request)
    return redirect("users:login_page")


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

        name = request.POST.get("name")
        email = request.POST.get("email")
        password = request.POST.get("password")
        role = request.POST.get("role")
        department = request.POST.get("department", "")
        status = request.POST.get("status")

        # Pega a imagem enviada pelo formulário
        face_image = request.FILES.get("face_image")

        if not all([name, email, password]):
            messages.error(request, "Preencha todos os campos obrigatórios.")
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
            messages.error(request, "Já existe um usuário com este e-mail.")
            return redirect("users:user_management")

        Profile.objects.create(
            user=user,
            role=role,
            department=department,
            status=status,
            face_image=face_image,  # salva a imagem
        )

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
            messages.error(request, "Você não pode deletar a si mesmo.")
            return redirect("users:user_management")

        user = get_object_or_404(User, id=user_id)
        user.delete()
        messages.success(request, "Usuário deletado com sucesso!")

    return redirect("users:user_management")


# ATIVAR/DESATIVAR USUÁRIO
@login_required
@admin_required
def user_toggle_status(request, user_id):
    user = get_object_or_404(User, id=user_id)

    if request.user.id == user.id:
        messages.error(request, "Você não pode desativar a si mesmo.")
        return redirect("users:user_management")

    if request.method == "POST":
        user.is_active = "is_active" in request.POST
        user.save()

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