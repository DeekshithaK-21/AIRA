from django.urls import path
from . import views
from .views import create_admin
urlpatterns = [

    # =========================
    # AUTH
    # =========================
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),

    # =========================
    # DASHBOARD
    # =========================
    path('dashboard/', views.dashboard, name='dashboard'),

    # =========================
    # ADMIN PANEL
    # =========================
    path('create-admin/', create_admin),
    path('admin-panel/approvals/', views.approvals, name='approvals'),
    path('admin-panel/approve/<int:user_id>/', views.approve_user, name='approve_user'),
    path('admin-panel/assign-courses/<int:user_id>/', views.assign_courses, name='assign_courses'),
]