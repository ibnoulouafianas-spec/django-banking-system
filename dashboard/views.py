from django.views.generic import TemplateView
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncMonth, TruncDay
from django.utils import timezone
from django.shortcuts import redirect
from datetime import timedelta
from decimal import Decimal
from django.contrib.auth.mixins import LoginRequiredMixin

from customers.models import Customer
from bank_accounts.models import BankAccount
from transactions.models import Transaction


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'dashboard/index.html'
    login_url = 'accounts:login'

    def get_template_names(self):
        user = self.request.user
        if user.role == 'customer':
            return ['dashboard/customer_index.html']
        if user.role == 'admin' or user.is_superuser:
            return ['dashboard/admin_index.html']
        if user.role == 'chef_agence':
            return ['dashboard/chef_index.html']
        return [self.template_name]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        if user.role == 'customer':
            profile = getattr(user, 'customer_profile', None)
            if profile:
                context['customer'] = profile
                context['accounts'] = profile.bank_accounts.exclude(status='closed')
                context['demands'] = profile.demands.all()[:5]
            else:
                context['customer'] = None
                context['accounts'] = []
                context['demands'] = []
            return context

        if user.role == 'chef_agence':
            return self._chef_context(context)

        if user.role == 'admin' or user.is_superuser:
            return self._admin_context(context)

        now = timezone.now()
        first_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        last_month_start = (first_of_month - timedelta(days=1)).replace(day=1)

        # Key metrics
        context['total_customers'] = Customer.objects.filter(is_active=True).count()
        context['total_accounts'] = BankAccount.objects.exclude(status='closed').count()
        context['active_accounts'] = BankAccount.objects.filter(status='active').count()
        context['suspended_accounts'] = BankAccount.objects.filter(status='suspended').count()

        # Current month transactions
        month_transactions = Transaction.objects.filter(
            created_at__gte=first_of_month,
            status='completed'
        )

        context['monthly_deposits'] = month_transactions.filter(
            transaction_type='deposit'
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

        context['monthly_withdrawals'] = month_transactions.filter(
            transaction_type='withdrawal'
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

        context['monthly_transfers'] = Transaction.objects.filter(
            created_at__gte=first_of_month,
            transaction_type='transfer',
            status='completed'
        ).count()

        # Total volume
        context['total_deposits'] = Transaction.objects.filter(
            transaction_type='deposit', status='completed'
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

        context['total_withdrawals'] = Transaction.objects.filter(
            transaction_type='withdrawal', status='completed'
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

        context['total_transactions'] = Transaction.objects.filter(
            status='completed'
        ).count()

        # Recent transactions
        context['recent_transactions'] = Transaction.objects.filter(
            status='completed'
        ).select_related(
            'source_account__customer', 'destination_account__customer', 'processed_by'
        )[:10]

        # Monthly chart data (last 6 months)
        six_months_ago = now - timedelta(days=180)
        monthly_stats = Transaction.objects.filter(
            created_at__gte=six_months_ago,
            status='completed'
        ).annotate(
            month=TruncMonth('created_at')
        ).values('month', 'transaction_type').annotate(
            total=Sum('amount')
        ).order_by('month')

        months_labels = []
        deposits_data = []
        withdrawals_data = []

        stats_by_month = {}
        for stat in monthly_stats:
            key = stat['month'].strftime('%Y-%m')
            if key not in stats_by_month:
                stats_by_month[key] = {'deposit': 0, 'withdrawal': 0, 'transfer': 0}
            stats_by_month[key][stat['transaction_type']] = float(stat['total'])

        for key, data in sorted(stats_by_month.items()):
            months_labels.append(key)
            deposits_data.append(data['deposit'])
            withdrawals_data.append(data['withdrawal'])

        context['months_labels'] = months_labels
        context['deposits_data'] = deposits_data
        context['withdrawals_data'] = withdrawals_data

        # Account type distribution
        account_types = BankAccount.objects.values(
            'account_type__name'
        ).annotate(count=Count('id')).order_by('-count')
        context['account_type_labels'] = [a['account_type__name'] for a in account_types]
        context['account_type_data'] = [a['count'] for a in account_types]

        # Recent customers
        context['recent_customers'] = Customer.objects.filter(
            is_active=True
        ).select_related('created_by')[:5]

        # Financial totals
        context['total_balance'] = BankAccount.objects.exclude(
            status='closed'
        ).aggregate(total=Sum('balance'))['total'] or Decimal('0.00')

        return context

    # ------------------------- Chef d'agence dashboard -------------------------
    def _chef_context(self, ctx):
        now = timezone.now()
        start = now - timedelta(days=30)

        ctx['active_customers'] = Customer.objects.filter(is_active=True).count()
        ctx['new_customers_30d'] = Customer.objects.filter(registration_date__gte=start).count()
        ctx['active_accounts'] = BankAccount.objects.filter(status='active').count()
        ctx['total_balance'] = BankAccount.objects.exclude(status='closed').aggregate(t=Sum('balance'))['t'] or Decimal('0.00')

        completed = Transaction.objects.filter(created_at__gte=start, status='completed')
        ctx['transactions_30d'] = completed.count()
        ctx['deposits_30d'] = completed.filter(transaction_type='deposit').aggregate(t=Sum('amount'))['t'] or Decimal('0.00')
        ctx['withdrawals_30d'] = completed.filter(transaction_type='withdrawal').aggregate(t=Sum('amount'))['t'] or Decimal('0.00')

        try:
            from transactions.models import TransactionApproval
            ctx['pending_approvals'] = TransactionApproval.objects.filter(status='pending').count()
            ctx['recent_approvals'] = TransactionApproval.objects.filter(status='pending').select_related(
                'transaction', 'requested_by'
            ).order_by('-created_at')[:5]
        except Exception:
            ctx['pending_approvals'] = 0
            ctx['recent_approvals'] = []

        try:
            from credits.models import CreditApplication, CreditAnalysis
            ctx['credits_pending'] = CreditApplication.objects.filter(
                status__in=['submitted', 'under_review', 'analyzed']
            ).count()
            ctx['credits_high_risk'] = CreditAnalysis.objects.filter(risk_level__in=['high', 'critical']).count()
        except Exception:
            ctx['credits_pending'] = 0
            ctx['credits_high_risk'] = 0

        ctx['vip_count'] = Customer.objects.filter(is_vip=True, is_active=True).count()
        return ctx

    # ----------------------------- Admin dashboard -----------------------------
    def _admin_context(self, ctx):
        now = timezone.now()
        start = now - timedelta(days=30)

        ctx['total_customers'] = Customer.objects.count()
        ctx['active_customers'] = Customer.objects.filter(is_active=True).count()
        ctx['total_accounts'] = BankAccount.objects.count()
        ctx['total_balance'] = BankAccount.objects.exclude(status='closed').aggregate(t=Sum('balance'))['t'] or Decimal('0.00')
        ctx['total_transactions'] = Transaction.objects.count()
        ctx['transactions_30d'] = Transaction.objects.filter(created_at__gte=start).count()

        try:
            from employees.models import Employee
            ctx['total_employees'] = Employee.objects.filter(status='active').count()
        except Exception:
            ctx['total_employees'] = 0

        try:
            from core.models import AuditLog, BackupRecord, Role, Permission
            ctx['recent_logs'] = AuditLog.objects.select_related('user').order_by('-timestamp')[:8]
            ctx['recent_backups'] = BackupRecord.objects.order_by('-created_at')[:3]
            ctx['role_count'] = Role.objects.count()
            ctx['permission_count'] = Permission.objects.count()
        except Exception:
            ctx['recent_logs'] = []
            ctx['recent_backups'] = []
            ctx['role_count'] = 0
            ctx['permission_count'] = 0

        try:
            from cards.models import BankCard
            ctx['total_cards'] = BankCard.objects.count()
            ctx['blocked_cards'] = BankCard.objects.filter(status='blocked').count()
        except Exception:
            ctx['total_cards'] = ctx['blocked_cards'] = 0

        try:
            from credits.models import CreditApplication
            ctx['total_credits'] = CreditApplication.objects.count()
        except Exception:
            ctx['total_credits'] = 0

        try:
            from branches.models import Branch
            ctx['total_branches'] = Branch.objects.filter(is_active=True).count()
        except Exception:
            ctx['total_branches'] = 0
        return ctx
