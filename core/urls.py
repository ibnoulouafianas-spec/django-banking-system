from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.AdminHubView.as_view(), name='admin_hub'),

    # Notifications
    path('notifications/', views.NotificationListView.as_view(), name='notification_list'),
    path('notifications/<int:pk>/read/', views.MarkNotificationReadView.as_view(), name='notification_read'),
    path('notifications/<int:pk>/delete/', views.DeleteNotificationView.as_view(), name='notification_delete'),
    path('notifications/mark-all-read/', views.MarkAllNotificationsReadView.as_view(), name='notification_mark_all_read'),
    path('notifications/clear-read/', views.ClearReadNotificationsView.as_view(), name='notification_clear_read'),

    path('audit-log/', views.AuditLogListView.as_view(), name='audit_log'),
    path('roles/', views.RoleListView.as_view(), name='role_list'),
    path('roles/add/', views.RoleCreateView.as_view(), name='role_add'),
    path('roles/<int:pk>/edit/', views.RoleUpdateView.as_view(), name='role_edit'),
    path('permissions/', views.PermissionListView.as_view(), name='permission_list'),
    path('permissions/add/', views.PermissionCreateView.as_view(), name='permission_add'),
    path('config/', views.SystemConfigListView.as_view(), name='config_list'),
    path('config/add/', views.SystemConfigCreateView.as_view(), name='config_add'),
    path('config/<int:pk>/edit/', views.SystemConfigUpdateView.as_view(), name='config_edit'),
    path('backups/', views.BackupListView.as_view(), name='backup_list'),
    path('backups/create/', views.CreateBackupView.as_view(), name='backup_create'),
    path('backups/<int:pk>/download/', views.DownloadBackupView.as_view(), name='backup_download'),
    path('reporting/', views.ReportingGlobalView.as_view(), name='reporting_global'),
]
