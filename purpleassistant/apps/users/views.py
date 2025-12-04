from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from .models import Profile

def login_page(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect('dashboard:dashboard')  # muda para sua página inicial
        else:
            messages.error(request, 'Usuário ou senha inválidos.')

    return render(request, 'users/auth/login_page.html')

def logout_view(request):
    logout(request)
    return redirect('users:login_page')

@login_required(login_url='users:login_page')
def user_management(request):
    users = User.objects.select_related("profile").all()

    total_users = users.count()
    active_users = users.filter(is_active=True).count()
    admin_users = users.filter(profile__role="admin").count()

    return render(request, "users/admin/user_management.html", {
        "users": users,
        "total_users": total_users,
        "active_users": active_users,
        "admin_users": admin_users,
    })



def user_create(request):
    if request.method == "POST":
        name = request.POST["name"]
        email = request.POST["email"]
        password = request.POST["password"]

        role = request.POST["role"]
        department = request.POST.get("department", "")
        status = request.POST["status"]

        # 1. Criar usuário Django
        user = User.objects.create(
            username=email,   # obrigatório
            first_name=name,  # salvando nome
            email=email,
        )
        user.set_password(password)
        user.save()

        # 2. Criar Profile associado
        Profile.objects.create(
            user=user,
            role=role,
            department=department,
            status=status,
        )

        messages.success(request, "Usuário criado com sucesso!")
        return redirect("users:user_management")

    return redirect("users:user_management")

def user_delete(request):
    if request.method == "POST":
        User.objects.filter(id=request.POST["user_id"]).delete()
        return redirect("users:user_management")


def user_toggle_status(request, user_id):
    user = get_object_or_404(User, id=user_id)

    if request.method == "POST":
        # Se o checkbox for enviado → ativo
        is_active = "is_active" in request.POST
        user.is_active = is_active
        user.save()

    return redirect("users:user_management")


def user_edit(request, user_id):
    user = get_object_or_404(User, id=user_id)
    profile = user.profile

    if request.method == "POST":
        user.first_name = request.POST.get("name")
        user.email = request.POST.get("email")

        profile.role = request.POST.get("role")
        profile.department = request.POST.get("department")

        # Status
        status = request.POST.get("status")
        user.is_active = True if status == "active" else False

        # Senha
        password = request.POST.get("password")
        if password:
            user.set_password(password)

        user.save()
        profile.save()

        return redirect("users:user_management")

    return redirect("users:user_management")
