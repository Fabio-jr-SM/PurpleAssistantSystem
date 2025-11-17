from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required(login_url='users:login_page')
def networkconfig(request):
    return render(request,'networkconfig/networkconfig.html')
