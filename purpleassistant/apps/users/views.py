from django.shortcuts import render

def login_page(request):
    return render(request,'users/auth/login_page.html')