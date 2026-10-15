from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    path('',views.login_page,name='login_page'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),

    #admin url
    path('user_management/',views.user_management,name='user_management'),
    path('create/', views.user_create, name="user_create"),
    path('delete/', views.user_delete, name="user_delete"),
    path("toggle-status/<int:user_id>/", views.user_toggle_status, name="user_toggle_status"),
    path("edit/<int:user_id>/", views.user_edit, name="user_edit"),
    path("api/users/", views.users_api, name="users_api")
]
