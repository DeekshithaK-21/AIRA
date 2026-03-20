from django.urls import path
from . import views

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
    path('admin-panel/approvals/', views.approvals, name='approvals'),
    path('admin-panel/approve/<int:user_id>/', views.approve_user, name='approve_user'),
    path('admin-panel/assign-courses/<int:user_id>/', views.assign_courses, name='assign_courses'),
]