from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import ListView, CreateView, DetailView, View

from core.mixins import EmployeeRequiredMixin
from .forms import BlockCardForm, IssueCardForm
from .models import BankCard, CardBlockRequest


class CardListView(LoginRequiredMixin, ListView):
    model = BankCard
    template_name = 'cards/list.html'
    context_object_name = 'cards'
    paginate_by = 20

    def get_queryset(self):
        qs = BankCard.objects.select_related('account', 'account__customer', 'issued_by').order_by('-issued_at')
        if self.request.user.role == 'customer':
            qs = qs.filter(account__customer__user=self.request.user)
        status = self.request.GET.get('status')
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['status'] = self.request.GET.get('status', '')
        return ctx


class CardDetailView(LoginRequiredMixin, DetailView):
    model = BankCard
    template_name = 'cards/detail.html'
    context_object_name = 'card'

    def get_queryset(self):
        qs = super().get_queryset().select_related('account', 'account__customer', 'issued_by')
        if self.request.user.role == 'customer':
            qs = qs.filter(account__customer__user=self.request.user)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['block_requests'] = self.object.block_requests.select_related(
            'requested_by', 'processed_by'
        )[:10]
        ctx['block_form'] = BlockCardForm()
        return ctx


class IssueCardView(EmployeeRequiredMixin, CreateView):
    model = BankCard
    form_class = IssueCardForm
    template_name = 'cards/form.html'
    success_url = reverse_lazy('cards:list')

    def form_valid(self, form):
        form.instance.issued_by = self.request.user
        form.instance.status = BankCard.Status.PENDING
        messages.success(self.request, 'Carte émise avec succès. Activation requise avant utilisation.')
        return super().form_valid(form)


class ActivateCardView(EmployeeRequiredMixin, View):
    def post(self, request, pk):
        card = get_object_or_404(BankCard, pk=pk)
        if card.status == BankCard.Status.PENDING:
            card.activate()
            messages.success(request, f"Carte {card.masked_number} activée.")
        else:
            messages.warning(request, "Cette carte ne peut être activée dans son état actuel.")
        return redirect('cards:detail', pk=pk)


class BlockCardView(LoginRequiredMixin, View):
    """Customer files a block request; employees process it immediately."""

    def post(self, request, pk):
        card = get_object_or_404(BankCard, pk=pk)
        if request.user.role == 'customer' and card.account.customer.user_id != request.user.id:
            messages.error(request, "Accès refusé.")
            return redirect('cards:list')
        form = BlockCardForm(request.POST)
        if not form.is_valid():
            messages.error(request, "Formulaire invalide.")
            return redirect('cards:detail', pk=pk)
        br = form.save(commit=False)
        br.card = card
        br.requested_by = request.user
        if request.user.role == 'customer':
            br.status = CardBlockRequest.Status.PENDING
            br.save()
            # Customers can also immediately block their own card (safety-first)
            card.block(reason=br.get_reason_display())
            messages.success(request, "Carte bloquée immédiatement. Votre demande sera examinée.")
        else:
            br.status = CardBlockRequest.Status.PROCESSED
            br.processed_by = request.user
            br.processed_at = timezone.now()
            br.save()
            card.block(reason=br.get_reason_display())
            messages.success(request, f"Carte {card.masked_number} bloquée.")
        return redirect('cards:detail', pk=pk)


class UnblockCardView(EmployeeRequiredMixin, View):
    def post(self, request, pk):
        card = get_object_or_404(BankCard, pk=pk)
        if card.status != BankCard.Status.BLOCKED:
            messages.warning(request, "Cette carte n'est pas bloquée.")
            return redirect('cards:detail', pk=pk)
        card.unblock()
        messages.success(request, f"Carte {card.masked_number} débloquée.")
        return redirect('cards:detail', pk=pk)


class ProcessBlockRequestView(EmployeeRequiredMixin, View):
    def post(self, request, pk):
        br = get_object_or_404(CardBlockRequest, pk=pk)
        action = request.POST.get('action')
        if action == 'approve':
            br.status = CardBlockRequest.Status.PROCESSED
            br.processed_by = request.user
            br.processed_at = timezone.now()
            br.save()
            br.card.block(reason=br.get_reason_display())
            messages.success(request, "Blocage approuvé et appliqué.")
        elif action == 'reject':
            br.status = CardBlockRequest.Status.REJECTED
            br.processed_by = request.user
            br.processed_at = timezone.now()
            br.save()
            messages.warning(request, "Demande rejetée.")
        return redirect('cards:detail', pk=br.card_id)


class BlockRequestListView(EmployeeRequiredMixin, ListView):
    model = CardBlockRequest
    template_name = 'cards/block_requests.html'
    context_object_name = 'block_requests'
    paginate_by = 25

    def get_queryset(self):
        return CardBlockRequest.objects.select_related(
            'card', 'card__account', 'card__account__customer', 'requested_by'
        ).order_by('-created_at')
