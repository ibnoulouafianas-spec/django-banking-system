from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import (
    ListView, CreateView, UpdateView, DetailView, DeleteView, View
)
from django.shortcuts import redirect, get_object_or_404
from django.db.models import Q, ProtectedError
from django.contrib.auth import get_user_model

from .models import Customer
from .forms import CustomerForm, CustomerSearchForm
from core.mixins import EmployeeRequiredMixin, BankingLoginRequiredMixin
from core.decorators import employee_required
from django.utils.decorators import method_decorator

User = get_user_model()


class CustomerListView(EmployeeRequiredMixin, ListView):
    model = Customer
    template_name = 'customers/list.html'
    context_object_name = 'customers'
    paginate_by = 20

    def get_queryset(self):
        queryset = Customer.objects.select_related('user', 'created_by').all()
        query = self.request.GET.get('query', '')
        if query:
            queryset = queryset.filter(
                Q(full_name__icontains=query) |
                Q(cin__icontains=query) |
                Q(email__icontains=query) |
                Q(phone__icontains=query)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_form'] = CustomerSearchForm(self.request.GET)
        context['query'] = self.request.GET.get('query', '')
        return context


class CustomerCreateView(EmployeeRequiredMixin, CreateView):
    model = Customer
    form_class = CustomerForm
    template_name = 'customers/form.html'
    success_url = reverse_lazy('customers:list')

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, 'Client créé avec succès.')
        return super().form_valid(form)


class CustomerUpdateView(EmployeeRequiredMixin, UpdateView):
    model = Customer
    form_class = CustomerForm
    template_name = 'customers/form.html'
    success_url = reverse_lazy('customers:list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_update'] = True
        return context

    def form_valid(self, form):
        messages.success(self.request, 'Client mis à jour avec succès.')
        return super().form_valid(form)


class CustomerDetailView(EmployeeRequiredMixin, DetailView):
    model = Customer
    template_name = 'customers/detail.html'
    context_object_name = 'customer'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['accounts'] = self.object.bank_accounts.all()
        from transactions.models import Transaction
        context['recent_transactions'] = Transaction.objects.filter(
            Q(source_account__customer=self.object) |
            Q(destination_account__customer=self.object)
        ).select_related('source_account', 'destination_account',
                          'processed_by')[:10]
        return context


class CustomerDeleteView(EmployeeRequiredMixin, DeleteView):
    model = Customer
    template_name = 'customers/confirm_delete.html'
    success_url = reverse_lazy('customers:list')
    context_object_name = 'customer'

    def post(self, request, *args, **kwargs):
        from django.db import transaction as db_transaction
        from transactions.models import Transaction
        from bank_accounts.models import BankAccount

        self.object = self.get_object()
        try:
            with db_transaction.atomic():
                # Get all bank accounts belonging to this customer
                bank_accounts = BankAccount.objects.filter(customer=self.object)

                # Delete all transactions linked to this customer's accounts or directly to customer
                Transaction.objects.filter(
                    Q(source_account__in=bank_accounts) |
                    Q(destination_account__in=bank_accounts) |
                    Q(customer=self.object)
                ).delete()

                # Now delete the customer (bank accounts cascade via on_delete=CASCADE)
                self.object.delete()

            messages.success(request, 'Client supprimé avec succès.')
            return redirect(self.success_url)
        except Exception as e:
            messages.error(request, f"Erreur lors de la suppression du client: {str(e)}")
            return redirect('customers:list')


class CustomerDeactivateView(EmployeeRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        customer = get_object_or_404(Customer, pk=kwargs['pk'])
        customer.is_active = False
        customer.save(update_fields=['is_active'])
        # Deactivate all accounts
        customer.bank_accounts.all().update(status='suspended')
        messages.success(request, f'Client {customer.full_name} désactivé.')
        return redirect('customers:list')


class CustomerActivateView(EmployeeRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        customer = get_object_or_404(Customer, pk=kwargs['pk'])
        customer.is_active = True
        customer.save(update_fields=['is_active'])
        messages.success(request, f'Client {customer.full_name} activé.')
        return redirect('customers:list')


class CustomerVipUpdateView(View):
    def dispatch(self, request, *args, **kwargs):
        if not (request.user.is_authenticated and request.user.is_chef_agence):
            messages.error(request, "Accès réservé au chef d'agence.")
            return redirect('customers:list')
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, pk):
        customer = get_object_or_404(Customer, pk=pk)
        customer.is_vip = request.POST.get('is_vip') == 'on'
        customer.vip_tier = request.POST.get('vip_tier', '') if customer.is_vip else ''
        customer.vip_notes = request.POST.get('vip_notes', '')
        rm_id = request.POST.get('relationship_manager')
        if rm_id:
            customer.relationship_manager_id = rm_id
        else:
            customer.relationship_manager = None
        customer.save(update_fields=['is_vip', 'vip_tier', 'vip_notes', 'relationship_manager'])
        if customer.is_vip:
            messages.success(request, f"{customer.full_name} marqué comme client VIP.")
        else:
            messages.info(request, f"Statut VIP retiré pour {customer.full_name}.")
        return redirect('customers:detail', pk=pk)


from django.contrib.auth.mixins import LoginRequiredMixin
from .models import Demand
from .forms import DemandForm


class DemandListView(LoginRequiredMixin, ListView):
    model = Demand
    template_name = 'customers/demand_list.html'
    context_object_name = 'demands'
    paginate_by = 20

    def get_queryset(self):
        if self.request.user.role == 'customer':
            return Demand.objects.filter(customer__user=self.request.user).select_related('customer')
        else:
            queryset = Demand.objects.select_related('customer').all()
            status = self.request.GET.get('status', '')
            if status:
                queryset = queryset.filter(status=status)
            return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['status'] = self.request.GET.get('status', '')
        return context


class DemandCreateView(LoginRequiredMixin, CreateView):
    model = Demand
    form_class = DemandForm
    template_name = 'customers/demand_form.html'
    success_url = reverse_lazy('customers:demand_list')

    def dispatch(self, request, *args, **kwargs):
        if request.user.role != 'customer':
            messages.error(request, "Seuls les clients peuvent soumettre des demandes.")
            return redirect('dashboard:index')
        if not hasattr(request.user, 'customer_profile'):
            messages.error(request, "Aucun profil client n'est associé à votre compte.")
            return redirect('dashboard:index')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.customer = self.request.user.customer_profile
        form.instance.status = 'pending'
        messages.success(self.request, 'Votre demande a été soumise avec succès.')
        return super().form_valid(form)


class DemandDetailView(LoginRequiredMixin, DetailView):
    model = Demand
    template_name = 'customers/demand_detail.html'
    context_object_name = 'demand'

    def dispatch(self, request, *args, **kwargs):
        demand = self.get_object()
        if request.user.role == 'customer' and demand.customer.user != request.user:
            messages.error(request, "Accès refusé. Vous ne pouvez pas consulter cette demande.")
            return redirect('dashboard:index')
        return super().dispatch(request, *args, **kwargs)


class DemandStatusUpdateView(EmployeeRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        demand = get_object_or_404(Demand, pk=kwargs['pk'])
        action = request.POST.get('action')
        if action == 'approve':
            demand.status = 'approved'
            messages.success(request, f'La demande #{demand.id} a été approuvée.')
        elif action == 'reject':
            demand.status = 'rejected'
            messages.warning(request, f'La demande #{demand.id} a été rejetée.')
        demand.save()
        return redirect('customers:demand_detail', pk=demand.pk)
