from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User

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
    return render(request,'users/admin/user_management.html')