from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import (
    ListView, CreateView, DetailView, TemplateView, FormView, View
)
from django.shortcuts import redirect, get_object_or_404
from django.db.models import Q, Sum

from django.utils import timezone
from decimal import Decimal

from django.contrib.auth.mixins import LoginRequiredMixin
from .models import (
    Transaction, TransactionFee, TransactionApproval,
    SENSITIVE_AMOUNT_THRESHOLD, needs_sensitive_validation,
)
from .forms import (
    DepositForm, WithdrawalForm, TransferForm,
    CustomerTransferForm, TransactionSearchForm, TransactionFilterForm
)
from core.mixins import EmployeeRequiredMixin
from core.utils import generate_transaction_id


class TransactionListView(EmployeeRequiredMixin, ListView):
    model = Transaction
    template_name = 'transactions/list.html'
    context_object_name = 'transactions'
    paginate_by = 25

    def get_queryset(self):
        queryset = Transaction.objects.select_related(
            'source_account__customer', 'destination_account__customer', 'processed_by'
        ).all()

        query = self.request.GET.get('query', '')
        ttype = self.request.GET.get('transaction_type', '')
        status = self.request.GET.get('status', '')
        date_from = self.request.GET.get('date_from', '')
        date_to = self.request.GET.get('date_to', '')

        if query:
            queryset = queryset.filter(
                Q(transaction_id__icontains=query) |
                Q(source_account__account_number__icontains=query) |
                Q(destination_account__account_number__icontains=query) |
                Q(description__icontains=query)
            )
        if ttype:
            queryset = queryset.filter(transaction_type=ttype)
        if status:
            queryset = queryset.filter(status=status)
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = TransactionFilterForm(self.request.GET)
        context['search_form'] = TransactionSearchForm(self.request.GET)

        queryset = self.get_queryset()
        context['total_amount'] = queryset.aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0.00')

        return context


class TransactionDetailView(EmployeeRequiredMixin, DetailView):
    model = Transaction
    template_name = 'transactions/detail.html'
    context_object_name = 'transaction'


class DepositView(EmployeeRequiredMixin, FormView):
    template_name = 'transactions/deposit.html'
    form_class = DepositForm
    success_url = reverse_lazy('transactions:list')

    def form_valid(self, form):
        account = form.cleaned_data['account']
        amount = form.cleaned_data['amount']
        description = form.cleaned_data['description']

        try:
            transaction = Transaction.objects.create(
                transaction_id=generate_transaction_id(),
                transaction_type='deposit',
                destination_account=account,
                amount=amount,
                status='pending',
                description=description or f'Deposit to {account.account_number}',
                processed_by=self.request.user,
            )
            transaction.process()

            messages.success(
                self.request,
                f'Deposit of {amount:,.2f} MAD to account {account.account_number} completed successfully.'
            )
            return redirect('transactions:detail', pk=transaction.pk)

        except Exception as e:
            messages.error(self.request, f"Échec de l'opération : {str(e)}")
            return self.form_invalid(form)


class WithdrawalView(EmployeeRequiredMixin, FormView):
    template_name = 'transactions/withdrawal.html'
    form_class = WithdrawalForm
    success_url = reverse_lazy('transactions:list')

    def form_valid(self, form):
        account = form.cleaned_data['account']
        amount = form.cleaned_data['amount']
        description = form.cleaned_data['description']

        try:
            transaction = Transaction.objects.create(
                transaction_id=generate_transaction_id(),
                transaction_type='withdrawal',
                source_account=account,
                amount=amount,
                status='pending',
                description=description or f'Withdrawal from {account.account_number}',
                processed_by=self.request.user,
            )

            if needs_sensitive_validation(amount, 'withdrawal') and not self.request.user.is_chef_agence:
                TransactionApproval.objects.create(
                    transaction=transaction,
                    threshold_amount=SENSITIVE_AMOUNT_THRESHOLD,
                    reason=f"Retrait > {SENSITIVE_AMOUNT_THRESHOLD} MAD",
                    requested_by=self.request.user,
                )
                messages.info(
                    self.request,
                    f"Opération sensible: retrait de {amount:,.2f} MAD en attente de validation du chef d'agence."
                )
                return redirect('transactions:detail', pk=transaction.pk)

            transaction.process()
            messages.success(
                self.request,
                f'Withdrawal of {amount:,.2f} MAD from account {account.account_number} completed.'
            )
            return redirect('transactions:detail', pk=transaction.pk)

        except ValueError as e:
            messages.error(self.request, str(e))
            return self.form_invalid(form)
        except Exception as e:
            messages.error(self.request, f"Échec de l'opération : {str(e)}")
            return self.form_invalid(form)


class TransferView(EmployeeRequiredMixin, FormView):
    template_name = 'transactions/transfer.html'
    form_class = TransferForm
    success_url = reverse_lazy('transactions:list')

    def form_valid(self, form):
        source = form.cleaned_data['source_account']
        destination = form.cleaned_data['destination_account']
        amount = form.cleaned_data['amount']
        description = form.cleaned_data['description']

        try:
            transaction = Transaction.objects.create(
                transaction_id=generate_transaction_id(),
                transaction_type='transfer',
                source_account=source,
                destination_account=destination,
                amount=amount,
                status='pending',
                description=description or f'Transfer from {source.account_number} to {destination.account_number}',
                processed_by=self.request.user,
            )

            if needs_sensitive_validation(amount, 'transfer') and not self.request.user.is_chef_agence:
                TransactionApproval.objects.create(
                    transaction=transaction,
                    threshold_amount=SENSITIVE_AMOUNT_THRESHOLD,
                    reason=f"Virement > {SENSITIVE_AMOUNT_THRESHOLD} MAD",
                    requested_by=self.request.user,
                )
                messages.info(
                    self.request,
                    f"Opération sensible: virement de {amount:,.2f} MAD en attente de validation du chef d'agence."
                )
                return redirect('transactions:detail', pk=transaction.pk)

            transaction.process()
            messages.success(
                self.request,
                f'Transfer of {amount:,.2f} MAD from {source.account_number} '
                f'to {destination.account_number} completed successfully.'
            )
            return redirect('transactions:detail', pk=transaction.pk)

        except ValueError as e:
            messages.error(self.request, str(e))
            return self.form_invalid(form)
        except Exception as e:
            messages.error(self.request, f"Échec du virement : {str(e)}")
            return self.form_invalid(form)


class ReversalView(EmployeeRequiredMixin, TemplateView):
    def post(self, request, *args, **kwargs):
        original = get_object_or_404(Transaction, pk=kwargs['pk'])

        if original.status != 'completed':
            messages.error(request, "Seules les opérations finalisées peuvent être annulées.")
            return redirect('transactions:detail', pk=original.pk)

        try:
            reversal = Transaction.objects.create(
                transaction_id=generate_transaction_id(),
                transaction_type=original.transaction_type,
                source_account=original.destination_account,
                destination_account=original.source_account,
                amount=original.amount,
                status='pending',
                description=f'REVERSAL of {original.transaction_id}: {original.description}',
                processed_by=request.user,
            )
            reversal.process()
            original.status = 'reversed'
            original.save(update_fields=['status'])

            messages.success(request, "Opération annulée avec succès.")
            return redirect('transactions:detail', pk=reversal.pk)

        except Exception as e:
            messages.error(request, f"Échec de l'annulation : {str(e)}")
            return redirect('transactions:detail', pk=original.pk)


class CustomerTransferView(LoginRequiredMixin, FormView):
    template_name = 'transactions/customer_transfer.html'
    form_class = CustomerTransferForm
    success_url = reverse_lazy('dashboard:index')

    def dispatch(self, request, *args, **kwargs):
        if request.user.role != 'customer':
            messages.error(request, "Cette page est réservée aux clients.")
            return redirect('dashboard:index')
        if not hasattr(request.user, 'customer_profile'):
            messages.error(request, "Aucun profil client n'est associé à votre compte.")
            return redirect('dashboard:index')
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['customer'] = self.request.user.customer_profile
        return kwargs

    def form_valid(self, form):
        source = form.cleaned_data['source_account']
        destination = form.cleaned_data['destination_account']
        amount = form.cleaned_data['amount']
        description = form.cleaned_data['description']

        try:
            transaction = Transaction.objects.create(
                transaction_id=generate_transaction_id(),
                transaction_type='transfer',
                source_account=source,
                destination_account=destination,
                amount=amount,
                status='pending',
                description=description or f'Virement en ligne de {source.account_number} à {destination.account_number}',
                processed_by=self.request.user,
            )
            transaction.process()

            messages.success(
                self.request,
                f'Virement de {amount:,.2f} MAD vers le compte {destination.account_number} effectué avec succès.'
            )
            return redirect('dashboard:index')

        except ValueError as e:
            messages.error(self.request, str(e))
            return self.form_invalid(form)
        except Exception as e:
            messages.error(self.request, f'Virement échoué: {str(e)}')
            return self.form_invalid(form)


class ApprovalQueueView(LoginRequiredMixin, ListView):
    template_name = 'transactions/approval_queue.html'
    context_object_name = 'approvals'
    paginate_by = 25

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_chef_agence:
            messages.error(request, "Accès réservé au chef d'agence ou à l'administrateur.")
            return redirect('dashboard:index')
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        qs = TransactionApproval.objects.select_related(
            'transaction', 'transaction__source_account', 'transaction__destination_account',
            'requested_by', 'decided_by'
        ).order_by('-created_at')
        status = self.request.GET.get('status')
        if status:
            qs = qs.filter(status=status)
        else:
            qs = qs.filter(status='pending')
        return qs


class ProcessApprovalView(LoginRequiredMixin, View):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_chef_agence:
            messages.error(request, "Accès réservé au chef d'agence.")
            return redirect('dashboard:index')
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, pk):
        approval = get_object_or_404(TransactionApproval, pk=pk)
        if approval.status != TransactionApproval.Status.PENDING:
            messages.warning(request, "Cette demande a déjà été traitée.")
            return redirect('transactions:approval_queue')
        action = request.POST.get('action')
        notes = request.POST.get('decision_notes', '').strip()

        if action == 'approve':
            try:
                approval.transaction.process()
                approval.status = TransactionApproval.Status.APPROVED
                approval.decided_by = request.user
                approval.decision_notes = notes
                approval.decided_at = timezone.now()
                approval.save()
                messages.success(request, f"Opération {approval.transaction.transaction_id} approuvée et exécutée.")
            except Exception as e:
                messages.error(request, f"Échec lors de l'exécution: {e}")
        elif action == 'reject':
            approval.status = TransactionApproval.Status.REJECTED
            approval.decided_by = request.user
            approval.decision_notes = notes
            approval.decided_at = timezone.now()
            approval.save()
            approval.transaction.status = 'cancelled'
            approval.transaction.failure_reason = f"Rejetée par {request.user}: {notes}"
            approval.transaction.save(update_fields=['status', 'failure_reason'])
            messages.warning(request, "Opération rejetée.")
        return redirect('transactions:approval_queue')
