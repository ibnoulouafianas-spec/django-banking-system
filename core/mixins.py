from django.contrib.auth.mixins import UserPassesTestMixin, LoginRequiredMixin
from django.shortcuts import redirect
from django.contrib import messages


class AdminRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and (
            self.request.user.role == 'admin' or self.request.user.is_superuser
        )

    def handle_no_permission(self):
        messages.error(self.request, "Accès refusé. Privilèges administrateur requis.")
        return redirect('dashboard:index')


class EmployeeRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return (
            self.request.user.is_authenticated
            and self.request.user.role in ('admin', 'chef_agence', 'employee')
        )

    def handle_no_permission(self):
        messages.error(self.request, "Accès refusé. Privilèges employé requis.")
        return redirect('dashboard:index')


class ChefAgenceRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return (
            self.request.user.is_authenticated
            and (self.request.user.role in ('admin', 'chef_agence') or self.request.user.is_superuser)
        )

    def handle_no_permission(self):
        messages.error(self.request, "Accès réservé au chef d'agence ou à l'administrateur.")
        return redirect('dashboard:index')


class BankingLoginRequiredMixin(LoginRequiredMixin):
    login_url = 'accounts:login'
    redirect_field_name = 'next'

    def handle_no_permission(self):
        messages.warning(self.request, "Veuillez vous connecter pour accéder à cette page.")
        return super().handle_no_permission()


class AuditLogMixin:
    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)
        if request.method == 'POST' and request.user.is_authenticated:
            self.log_action(request)
        return response

    def log_action(self, request):
        from core.models import AuditLog
        AuditLog.objects.create(
            user=request.user,
            action=f"{request.method} - {request.path}",
            ip_address=request.META.get('REMOTE_ADDR', ''),
            details=f"User {request.user} performed {request.method} on {request.path}"
        )
