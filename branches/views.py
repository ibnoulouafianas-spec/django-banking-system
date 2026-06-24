from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView, View

from core.mixins import AdminRequiredMixin, EmployeeRequiredMixin
from .forms import AssignEmployeeForm, BranchForm
from .models import Branch, BranchEmployee


class ChefAgenceRequiredMixin(LoginRequiredMixin):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_chef_agence:
            messages.error(request, "Accès réservé au chef d'agence.")
            return redirect('dashboard:index')
        return super().dispatch(request, *args, **kwargs)


class BranchListView(EmployeeRequiredMixin, ListView):
    model = Branch
    template_name = 'branches/list.html'
    context_object_name = 'branches'


class BranchCreateView(AdminRequiredMixin, CreateView):
    model = Branch
    form_class = BranchForm
    template_name = 'branches/form.html'
    success_url = reverse_lazy('branches:list')


class BranchUpdateView(AdminRequiredMixin, UpdateView):
    model = Branch
    form_class = BranchForm
    template_name = 'branches/form.html'
    success_url = reverse_lazy('branches:list')


class BranchDetailView(EmployeeRequiredMixin, DetailView):
    model = Branch
    template_name = 'branches/detail.html'
    context_object_name = 'branch'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['assignments'] = self.object.employees.select_related('employee__user').filter(is_current=True)
        ctx['assign_form'] = AssignEmployeeForm()
        return ctx


class AssignEmployeeView(AdminRequiredMixin, View):
    def post(self, request, pk):
        branch = get_object_or_404(Branch, pk=pk)
        form = AssignEmployeeForm(request.POST)
        if form.is_valid():
            assignment = form.save(commit=False)
            assignment.branch = branch
            # mark previous assignment for this employee as not current
            BranchEmployee.objects.filter(
                employee=assignment.employee, is_current=True
            ).update(is_current=False)
            assignment.save()
            messages.success(request, "Employé affecté à l'agence.")
        else:
            messages.error(request, "Affectation impossible.")
        return redirect('branches:detail', pk=pk)


class BranchKPIView(ChefAgenceRequiredMixin, TemplateView):
    template_name = 'branches/kpi.html'

    def get_context_data(self, **kwargs):
        from bank_accounts.models import BankAccount
        from customers.models import Customer
        from transactions.models import Transaction
        ctx = super().get_context_data(**kwargs)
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
        ctx['transfers_30d'] = completed.filter(transaction_type='transfer').aggregate(t=Sum('amount'))['t'] or Decimal('0.00')

        try:
            from credits.models import CreditApplication
            ctx['credits_pending'] = CreditApplication.objects.filter(
                status__in=['submitted', 'under_review', 'analyzed']
            ).count()
            ctx['credits_approved_amount'] = CreditApplication.objects.filter(
                status__in=['approved', 'disbursed']
            ).aggregate(t=Sum('amount_requested'))['t'] or Decimal('0.00')
        except Exception:
            ctx['credits_pending'] = 0
            ctx['credits_approved_amount'] = Decimal('0.00')

        try:
            from transactions.models import TransactionApproval
            ctx['pending_approvals'] = TransactionApproval.objects.filter(status='pending').count()
        except Exception:
            ctx['pending_approvals'] = 0

        try:
            from cards.models import BankCard
            ctx['active_cards'] = BankCard.objects.filter(status='active').count()
            ctx['blocked_cards'] = BankCard.objects.filter(status='blocked').count()
        except Exception:
            ctx['active_cards'] = 0
            ctx['blocked_cards'] = 0

        return ctx


class TeamSupervisionView(ChefAgenceRequiredMixin, TemplateView):
    template_name = 'branches/team.html'

    def get_context_data(self, **kwargs):
        from employees.models import Employee
        from transactions.models import Transaction
        ctx = super().get_context_data(**kwargs)
        now = timezone.now()
        start = now - timedelta(days=30)

        employees = Employee.objects.select_related('user').filter(status='active').order_by('user__last_name')
        rows = []
        for emp in employees:
            tx_qs = Transaction.objects.filter(processed_by=emp.user, created_at__gte=start)
            count = tx_qs.count()
            volume = tx_qs.filter(status='completed').aggregate(t=Sum('amount'))['t'] or Decimal('0.00')
            rows.append({
                'employee': emp,
                'tx_count': count,
                'tx_volume': volume,
            })
        ctx['rows'] = rows
        ctx['period_days'] = 30
        return ctx


class VipCustomersView(ChefAgenceRequiredMixin, ListView):
    template_name = 'branches/vip_list.html'
    context_object_name = 'customers'
    paginate_by = 25

    def get_queryset(self):
        from customers.models import Customer
        return Customer.objects.filter(is_vip=True, is_active=True).select_related('user').order_by('full_name')
