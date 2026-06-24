import os
import shutil
from decimal import Decimal

from django.conf import settings as dj_settings
from django.contrib import messages
from django.db.models import Sum
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import (
    CreateView, DetailView, ListView, TemplateView, UpdateView, View,
)

from django.contrib.auth.mixins import LoginRequiredMixin

from .mixins import AdminRequiredMixin
from .models import AuditLog, BackupRecord, Notification, Permission, Role, SystemConfig


class AuditLogListView(AdminRequiredMixin, ListView):
    model = AuditLog
    template_name = 'core/audit_log.html'
    context_object_name = 'logs'
    paginate_by = 50

    def get_queryset(self):
        qs = AuditLog.objects.select_related('user').order_by('-timestamp')
        q = self.request.GET.get('q')
        if q:
            qs = qs.filter(action__icontains=q)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        return ctx


class RoleListView(AdminRequiredMixin, ListView):
    model = Role
    template_name = 'core/role_list.html'
    context_object_name = 'roles'

    def get_queryset(self):
        return Role.objects.prefetch_related('permissions').order_by('code')


class RoleCreateView(AdminRequiredMixin, CreateView):
    model = Role
    template_name = 'core/role_form.html'
    fields = ('code', 'name', 'description', 'permissions')
    success_url = reverse_lazy('core:role_list')


class RoleUpdateView(AdminRequiredMixin, UpdateView):
    model = Role
    template_name = 'core/role_form.html'
    fields = ('code', 'name', 'description', 'permissions')
    success_url = reverse_lazy('core:role_list')


class PermissionListView(AdminRequiredMixin, ListView):
    model = Permission
    template_name = 'core/permission_list.html'
    context_object_name = 'permissions'


class PermissionCreateView(AdminRequiredMixin, CreateView):
    model = Permission
    template_name = 'core/permission_form.html'
    fields = ('code', 'name', 'category', 'description')
    success_url = reverse_lazy('core:permission_list')


class SystemConfigListView(AdminRequiredMixin, ListView):
    model = SystemConfig
    template_name = 'core/config_list.html'
    context_object_name = 'configs'


class SystemConfigCreateView(AdminRequiredMixin, CreateView):
    model = SystemConfig
    template_name = 'core/config_form.html'
    fields = ('key', 'value', 'description', 'category', 'is_sensitive')
    success_url = reverse_lazy('core:config_list')

    def form_valid(self, form):
        form.instance.updated_by = self.request.user
        return super().form_valid(form)


class SystemConfigUpdateView(AdminRequiredMixin, UpdateView):
    model = SystemConfig
    template_name = 'core/config_form.html'
    fields = ('value', 'description', 'category', 'is_sensitive')
    success_url = reverse_lazy('core:config_list')

    def form_valid(self, form):
        form.instance.updated_by = self.request.user
        return super().form_valid(form)


class BackupListView(AdminRequiredMixin, ListView):
    model = BackupRecord
    template_name = 'core/backup_list.html'
    context_object_name = 'backups'
    paginate_by = 25


class CreateBackupView(AdminRequiredMixin, View):
    def post(self, request):
        backup_dir = dj_settings.BASE_DIR / 'backups'
        try:
            backup_dir.mkdir(exist_ok=True)
            ts = timezone.now().strftime('%Y%m%d_%H%M%S')
            filename = f'banking_backup_{ts}.sqlite3'
            dest = backup_dir / filename
            source_db = dj_settings.BASE_DIR / 'db.sqlite3'
            shutil.copy(source_db, dest)
            size = os.path.getsize(dest)
            BackupRecord.objects.create(
                filename=filename, file_path=str(dest), size_bytes=size,
                status=BackupRecord.Status.SUCCESS,
                initiated_by=request.user,
                completed_at=timezone.now(),
                message='Sauvegarde manuelle créée.',
            )
            messages.success(request, f'Sauvegarde {filename} créée avec succès ({size:,} octets).')
        except Exception as e:
            BackupRecord.objects.create(
                filename=f'backup_failed_{timezone.now().strftime("%Y%m%d_%H%M%S")}',
                status=BackupRecord.Status.FAILED,
                initiated_by=request.user,
                message=str(e),
                completed_at=timezone.now(),
            )
            messages.error(request, f'Erreur lors de la sauvegarde: {e}')
        return redirect('core:backup_list')


class DownloadBackupView(AdminRequiredMixin, View):
    def get(self, request, pk):
        backup = get_object_or_404(BackupRecord, pk=pk)
        if not backup.file_path or not os.path.exists(backup.file_path):
            messages.error(request, "Fichier de sauvegarde introuvable.")
            return redirect('core:backup_list')
        return FileResponse(
            open(backup.file_path, 'rb'),
            as_attachment=True, filename=backup.filename,
        )


class ReportingGlobalView(AdminRequiredMixin, TemplateView):
    template_name = 'core/reporting_global.html'

    def get_context_data(self, **kwargs):
        from bank_accounts.models import BankAccount
        from customers.models import Customer
        from transactions.models import Transaction
        ctx = super().get_context_data(**kwargs)

        ctx['total_customers'] = Customer.objects.count()
        ctx['active_customers'] = Customer.objects.filter(is_active=True).count()
        ctx['vip_customers'] = Customer.objects.filter(is_vip=True).count()
        ctx['total_accounts'] = BankAccount.objects.count()
        ctx['active_accounts'] = BankAccount.objects.filter(status='active').count()
        ctx['total_balance'] = BankAccount.objects.exclude(status='closed').aggregate(
            t=Sum('balance')
        )['t'] or Decimal('0.00')
        ctx['total_transactions'] = Transaction.objects.count()
        ctx['transaction_volume'] = Transaction.objects.filter(status='completed').aggregate(
            t=Sum('amount')
        )['t'] or Decimal('0.00')

        try:
            from cards.models import BankCard
            ctx['total_cards'] = BankCard.objects.count()
            ctx['active_cards'] = BankCard.objects.filter(status='active').count()
            ctx['blocked_cards'] = BankCard.objects.filter(status='blocked').count()
        except Exception:
            ctx['total_cards'] = ctx['active_cards'] = ctx['blocked_cards'] = 0

        try:
            from credits.models import CreditApplication
            ctx['total_credits'] = CreditApplication.objects.count()
            ctx['approved_credits'] = CreditApplication.objects.filter(status__in=['approved', 'disbursed']).count()
            ctx['credit_volume'] = CreditApplication.objects.filter(
                status__in=['approved', 'disbursed']
            ).aggregate(t=Sum('amount_requested'))['t'] or Decimal('0.00')
        except Exception:
            ctx['total_credits'] = ctx['approved_credits'] = 0
            ctx['credit_volume'] = Decimal('0.00')

        try:
            from employees.models import Employee
            ctx['total_employees'] = Employee.objects.filter(status='active').count()
        except Exception:
            ctx['total_employees'] = 0

        try:
            from branches.models import Branch
            ctx['total_branches'] = Branch.objects.filter(is_active=True).count()
        except Exception:
            ctx['total_branches'] = 0

        try:
            from transactions.models import TransactionApproval
            ctx['pending_approvals'] = TransactionApproval.objects.filter(status='pending').count()
        except Exception:
            ctx['pending_approvals'] = 0

        return ctx


class NotificationListView(LoginRequiredMixin, ListView):
    model = Notification
    template_name = 'core/notification_list.html'
    context_object_name = 'notifications'
    paginate_by = 30

    def get_queryset(self):
        qs = Notification.objects.filter(user=self.request.user).order_by('-created_at')
        f = self.request.GET.get('filter')
        if f == 'unread':
            qs = qs.filter(is_read=False)
        elif f == 'read':
            qs = qs.filter(is_read=True)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filter'] = self.request.GET.get('filter', '')
        ctx['unread_total'] = Notification.objects.filter(user=self.request.user, is_read=False).count()
        return ctx


class MarkNotificationReadView(LoginRequiredMixin, View):
    """Mark a notification as read and follow the optional ?next= URL."""

    def get(self, request, pk):
        n = get_object_or_404(Notification, pk=pk, user=request.user)
        if not n.is_read:
            n.is_read = True
            n.save(update_fields=['is_read'])
        next_url = request.GET.get('next') or 'core:notification_list'
        if next_url.startswith('/'):
            return redirect(next_url)
        return redirect(next_url)

    def post(self, request, pk):
        return self.get(request, pk)


class MarkAllNotificationsReadView(LoginRequiredMixin, View):
    def post(self, request):
        updated = Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        messages.success(request, f"{updated} notification(s) marquée(s) comme lues.")
        return redirect('core:notification_list')


class DeleteNotificationView(LoginRequiredMixin, View):
    def post(self, request, pk):
        n = get_object_or_404(Notification, pk=pk, user=request.user)
        n.delete()
        messages.info(request, "Notification supprimée.")
        return redirect('core:notification_list')


class ClearReadNotificationsView(LoginRequiredMixin, View):
    def post(self, request):
        deleted, _ = Notification.objects.filter(user=request.user, is_read=True).delete()
        messages.info(request, f"{deleted} notification(s) lue(s) supprimée(s).")
        return redirect('core:notification_list')


class AdminHubView(AdminRequiredMixin, TemplateView):
    template_name = 'core/admin_hub.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['recent_logs'] = AuditLog.objects.select_related('user').order_by('-timestamp')[:10]
        ctx['recent_backups'] = BackupRecord.objects.order_by('-created_at')[:5]
        ctx['role_count'] = Role.objects.count()
        ctx['permission_count'] = Permission.objects.count()
        ctx['config_count'] = SystemConfig.objects.count()
        return ctx
