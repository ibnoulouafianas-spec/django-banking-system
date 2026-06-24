from django.contrib import admin
from .models import Employee


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('employee_id', 'user', 'position', 'department', 'status', 'hire_date')
    list_filter = ('status', 'department', 'hire_date')
    search_fields = ('employee_id', 'user__username', 'user__email', 'position', 'department')
    readonly_fields = ('employee_id', 'hire_date', 'created_by')
    list_select_related = ('user', 'created_by')
