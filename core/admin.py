from django.contrib import admin
from .models import AuditLog, BackupRecord, Notification, Permission, Role, SystemConfig


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'category')
    list_filter = ('category',)
    search_fields = ('code', 'name', 'category')


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'is_system', 'created_at')
    list_filter = ('is_system',)
    search_fields = ('code', 'name')
    filter_horizontal = ('permissions',)


@admin.register(SystemConfig)
class SystemConfigAdmin(admin.ModelAdmin):
    list_display = ('key', 'category', 'description', 'is_sensitive', 'updated_at', 'updated_by')
    list_filter = ('category', 'is_sensitive')
    search_fields = ('key', 'description')
    readonly_fields = ('updated_at', 'updated_by')


@admin.register(BackupRecord)
class BackupRecordAdmin(admin.ModelAdmin):
    list_display = ('filename', 'status', 'size_bytes', 'initiated_by', 'created_at', 'completed_at')
    list_filter = ('status',)
    readonly_fields = ('created_at', 'completed_at', 'size_bytes')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'message', 'is_read', 'created_at')
    list_filter = ('is_read',)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'ip_address', 'timestamp')
    list_filter = ('action', 'timestamp')
    search_fields = ('user__username', 'action', 'ip_address', 'details')
    readonly_fields = ('user', 'action', 'ip_address', 'details', 'timestamp')
    date_hierarchy = 'timestamp'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
