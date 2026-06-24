from django.contrib import admin
from .models import Branch, BranchEmployee


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'city', 'manager', 'is_active', 'opened_at')
    list_filter = ('is_active', 'city')
    search_fields = ('code', 'name', 'city')


@admin.register(BranchEmployee)
class BranchEmployeeAdmin(admin.ModelAdmin):
    list_display = ('employee', 'branch', 'role_at_branch', 'is_current', 'assigned_at')
    list_filter = ('is_current', 'branch')
