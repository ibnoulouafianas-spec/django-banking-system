from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DetailView, DeleteView, View, TemplateView
from django.shortcuts import redirect, get_object_or_404
from django.db.models import Q

from .models import Employee
from .forms import EmployeeForm
from core.mixins import AdminRequiredMixin


class EmployeeListView(AdminRequiredMixin, ListView):
    model = Employee
    template_name = 'employees/list.html'
    context_object_name = 'employees'
    paginate_by = 20

    def get_queryset(self):
        queryset = Employee.objects.select_related('user', 'created_by').all()
        query = self.request.GET.get('query', '')
        if query:
            queryset = queryset.filter(
                Q(user__first_name__icontains=query) |
                Q(user__last_name__icontains=query) |
                Q(employee_id__icontains=query) |
                Q(position__icontains=query) |
                Q(department__icontains=query)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['query'] = self.request.GET.get('query', '')
        return context


class EmployeeCreateView(AdminRequiredMixin, CreateView):
    model = Employee
    form_class = EmployeeForm
    template_name = 'employees/form.html'
    success_url = reverse_lazy('employees:list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from accounts.forms import EmployeeCreationForm
        if 'user_form' not in kwargs:
            context['user_form'] = EmployeeCreationForm()
        return context

    def post(self, request, *args, **kwargs):
        self.object = None
        from accounts.forms import EmployeeCreationForm
        user_form = EmployeeCreationForm(request.POST)
        form = self.get_form()

        if user_form.is_valid() and form.is_valid():
            user = user_form.save()
            employee = form.save(commit=False)
            employee.user = user
            employee.created_by = request.user
            employee.save()
            messages.success(request, f'Employee {user.get_full_name()} created.')
            return redirect(self.success_url)

        context = self.get_context_data()
        context['user_form'] = user_form
        context['form'] = form
        return self.render_to_response(context)


class EmployeeDetailView(AdminRequiredMixin, DetailView):
    model = Employee
    template_name = 'employees/detail.html'
    context_object_name = 'employee'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from transactions.models import Transaction
        context['recent_transactions'] = Transaction.objects.filter(
            processed_by=self.object.user
        )[:15]
        return context


class EmployeeUpdateView(AdminRequiredMixin, UpdateView):
    model = Employee
    form_class = EmployeeForm
    template_name = 'employees/form.html'
    success_url = reverse_lazy('employees:list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_update'] = True
        return context

    def form_valid(self, form):
        messages.success(self.request, 'Employé mis à jour.')
        return super().form_valid(form)


class EmployeeDeactivateView(AdminRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        employee = get_object_or_404(Employee, pk=kwargs['pk'])
        employee.status = 'inactive'
        employee.user.is_active = False
        employee.save(update_fields=['status'])
        employee.user.save(update_fields=['is_active'])
        messages.success(request, 'Employé désactivé.')
        return redirect('employees:list')


class EmployeeActivateView(AdminRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        employee = get_object_or_404(Employee, pk=kwargs['pk'])
        employee.status = 'active'
        employee.user.is_active = True
        employee.save(update_fields=['status'])
        employee.user.save(update_fields=['is_active'])
        messages.success(request, 'Employé activé.')
        return redirect('employees:list')


class EmployeeDeleteView(AdminRequiredMixin, DeleteView):
    model = Employee
    template_name = 'employees/confirm_delete.html'
    success_url = reverse_lazy('employees:list')
    context_object_name = 'employee'

    def delete(self, request, *args, **kwargs):
        employee = self.get_object()
        user = employee.user
        user_name = user.get_full_name()
        user.delete()
        messages.success(request, f'Employee {user_name} deleted successfully.')
        return redirect(self.success_url)
