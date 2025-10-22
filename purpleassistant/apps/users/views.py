from django.shortcuts import render

def login_page(request):
    return render(request,'users/auth/login_page.html')


def user_management(request):
    return render(request,'users/admin/user_management.html')