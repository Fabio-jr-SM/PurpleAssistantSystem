from django.contrib import admin
from django.urls import path,include
from django.conf import settings
from django.conf.urls.static import static
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('',views.home, name='home'),
    path('login/',include('apps.users.urls',namespace='users')),
    path('dashboard/',include('apps.dashboard.urls',namespace='dashboard')),
    path('history/',include('apps.history.urls',namespace='history')),
    path('networkconfig/',include('apps.networkconfig.urls',namespace='networkconfig')),
    path('reportscontent/',include('apps.reportscontent.urls',namespace='reportscontent')),
    path('assistantapi/',include('apps.assistantapi.urls',namespace='assistantapi')),
    path('reconhecimento/',include('apps.reconhecimento.urls',namespace='reconhecimento')),
    path('talk/',include('apps.talk.urls',namespace='talk')),
]  + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
