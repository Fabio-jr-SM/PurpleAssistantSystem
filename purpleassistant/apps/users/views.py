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
from apps.reportscontent.utils import create_log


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
        return redirect("dashboard:dashboard")

    return render(request, "users/auth/login_page.html")


# LOGOUT
def logout_view(request):
    create_log("info", "Users", "Logout realizado", user=request.user if request.user.is_authenticated else None)
    logout(request)
    return redirect("users:login_page")


# PAINEL ADMINISTRATIVO
@login_required
@admin_required
def user_management(request):
    create_log("info", "Users", "Painel de usuários carregado", user=request.user)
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
    create_log("info", "Users", "View de criação de usuário acessada", user=request.user)
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        password = request.POST.get("password")
        role = request.POST.get("role")
        department = request.POST.get("department", "")
        status = request.POST.get("status")

        if not all([name, email, password]):
            create_log("warning", "Users", "Criação de usuário sem campos obrigatórios", user=request.user)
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
            create_log("warning", "Users", "Tentativa de criar usuário duplicado", f"E-mail: {email}", request.user)
            messages.error(request, "Já existe um usuário com este e-mail.")
            return redirect("users:user_management")

        Profile.objects.create(
            user=user,
            role=role,
            department=department,
            status=status,
        )

        create_log("info", "Users", "Usuário criado com sucesso", f"E-mail: {email}", request.user)

        messages.success(request, "Usuário criado com sucesso!")
        return redirect("users:user_management")

    return redirect("users:user_management")


# EXCLUIR USUÁRIO
@login_required
@admin_required
def user_delete(request):
    create_log("info", "Users", "View de exclusão de usuário acessada", user=request.user)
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
    create_log("info", "Users", "View de alteração de status acessada", f"Usuário ID: {user_id}", request.user)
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
    create_log("info", "Users", "View de edição de usuário acessada", f"Usuário ID: {user_id}", request.user)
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

        create_log("info", "Users", "Usuário atualizado com sucesso", f"Usuário: {user.username}", request.user)

        messages.success(request, "Usuário atualizado!")
        return redirect("users:user_management")

    return redirect("users:user_management")


def users_api(request):
    create_log("info", "Users", "API de usuários consultada", user=request.user if request.user.is_authenticated else None)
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
