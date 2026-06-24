from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import (
    ListView, CreateView, UpdateView, DetailView, View, TemplateView
)
from django.shortcuts import redirect, get_object_or_404
from django.db.models import Q
from django.utils import timezone
from decimal import Decimal

from .models import BankAccount, AccountType
from .forms import BankAccountForm, BankAccountSearchForm, AccountTypeForm
from core.mixins import EmployeeRequiredMixin
from core.utils import generate_account_number, generate_full_iban


class AccountListView(EmployeeRequiredMixin, ListView):
    model = BankAccount
    template_name = 'accounts/list.html'
    context_object_name = 'accounts'
    paginate_by = 20

    def get_queryset(self):
        queryset = BankAccount.objects.select_related(
            'customer', 'account_type', 'opened_by'
        ).all()
        query = self.request.GET.get('query', '')
        status = self.request.GET.get('status', '')
        account_type = self.request.GET.get('account_type', '')

        if query:
            queryset = queryset.filter(
                Q(account_number__icontains=query) |
                Q(iban__icontains=query) |
                Q(customer__full_name__icontains=query) |
                Q(customer__cin__icontains=query)
            )
        if status:
            queryset = queryset.filter(status=status)
        if account_type:
            queryset = queryset.filter(account_type_id=account_type)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_form'] = BankAccountSearchForm(self.request.GET)
        return context


class AccountCreateView(EmployeeRequiredMixin, CreateView):
    model = BankAccount
    form_class = BankAccountForm
    template_name = 'accounts/form.html'
    success_url = reverse_lazy('bank_accounts:list')

    def get_initial(self):
        initial = super().get_initial()
        customer_pk = self.request.GET.get('customer')
        if customer_pk:
            initial['customer'] = customer_pk
        return initial

    def form_valid(self, form):
        account = form.save(commit=False)
        account.account_number = generate_account_number()
        account.iban = generate_full_iban()
        account.balance = form.cleaned_data['initial_deposit']
        account.opened_by = self.request.user
        account.save()

        if account.balance > 0:
            from transactions.models import Transaction
            Transaction.objects.create(
                transaction_id=f"DEP-{account.account_number}-001",
                source_account=account,
                destination_account=account,
                amount=account.balance,
                transaction_type='deposit',
                status='completed',
                description=f'Initial deposit for account {account.account_number}',
                processed_by=self.request.user,
            )

        messages.success(
            self.request,
            f'Account {account.account_number} opened successfully for '
            f'{account.customer.full_name}.'
        )
        return redirect('bank_accounts:detail', pk=account.pk)


class AccountDetailView(EmployeeRequiredMixin, DetailView):
    model = BankAccount
    template_name = 'accounts/detail.html'
    context_object_name = 'account'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from transactions.models import Transaction
        context['transactions'] = Transaction.objects.filter(
            Q(source_account=self.object) |
            Q(destination_account=self.object)
        ).select_related('source_account', 'destination_account', 'processed_by')[:20]
        return context


class AccountSuspendView(EmployeeRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        account = get_object_or_404(BankAccount, pk=kwargs['pk'])
        if account.status == 'closed':
            messages.error(request, "Impossible de suspendre un compte clôturé.")
        else:
            account.status = 'suspended'
            account.suspended_date = timezone.now()
            account.save(update_fields=['status', 'suspended_date'])
            messages.success(request, f'Compte {account.account_number} suspendu.')
        return redirect('bank_accounts:detail', pk=account.pk)


class AccountActivateView(EmployeeRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        account = get_object_or_404(BankAccount, pk=kwargs['pk'])
        account.status = 'active'
        account.suspended_date = None
        account.save(update_fields=['status', 'suspended_date'])
        messages.success(request, f'Compte {account.account_number} activé.')
        return redirect('bank_accounts:detail', pk=account.pk)


class AccountCloseView(EmployeeRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        account = get_object_or_404(BankAccount, pk=kwargs['pk'])
        if account.balance > 0:
            messages.error(
                request,
                "Impossible de clôturer un compte avec un solde positif. "
                "Veuillez d'abord transférer le solde."
            )
            return redirect('bank_accounts:detail', pk=account.pk)
        account.status = 'closed'
        account.closing_date = timezone.now()
        account.save(update_fields=['status', 'closing_date'])
        messages.success(request, f'Compte {account.account_number} clôturé.')
        return redirect('bank_accounts:detail', pk=account.pk)


class AccountDeleteView(EmployeeRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        from django.db import transaction as db_transaction
        from transactions.models import Transaction
        from django.db.models import Q

        account = get_object_or_404(BankAccount, pk=kwargs['pk'])

        # Only suspended accounts can be deleted
        if account.status != 'suspended':
            messages.error(
                request,
                "Seuls les comptes suspendus peuvent être supprimés. Suspendez le compte d'abord."
            )
            return redirect('bank_accounts:detail', pk=account.pk)

        customer_pk = account.customer.pk
        account_number = account.account_number

        try:
            with db_transaction.atomic():
                # Delete all transactions linked to this account (bypasses PROTECT)
                Transaction.objects.filter(
                    Q(source_account=account) | Q(destination_account=account)
                ).delete()

                # Now delete the account
                account.delete()

            messages.success(request, f'Compte {account_number} supprimé définitivement.')
            return redirect('customers:detail', pk=customer_pk)
        except Exception as e:
            messages.error(request, f"Erreur lors de la suppression du compte : {str(e)}")
            return redirect('bank_accounts:detail', pk=kwargs['pk'])


class AccountTypeListView(EmployeeRequiredMixin, ListView):
    model = AccountType
    template_name = 'accounts/account_types.html'
    context_object_name = 'account_types'


class AccountTypeCreateView(EmployeeRequiredMixin, CreateView):
    model = AccountType
    form_class = AccountTypeForm
    template_name = 'accounts/account_type_form.html'
    success_url = reverse_lazy('bank_accounts:account_types')

    def form_valid(self, form):
        messages.success(self.request, 'Type de compte créé.')
        return super().form_valid(form)


class AccountTypeUpdateView(EmployeeRequiredMixin, UpdateView):
    model = AccountType
    form_class = AccountTypeForm
    template_name = 'accounts/account_type_form.html'
    success_url = reverse_lazy('bank_accounts:account_types')

    def form_valid(self, form):
        messages.success(self.request, 'Type de compte mis à jour.')
        return super().form_valid(form)
