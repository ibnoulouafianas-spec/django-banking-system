from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView, TemplateView
from django.utils import timezone

from .models import User
from .forms import (
    LoginForm, UserRegistrationForm, UserProfileForm,
    CustomPasswordChangeForm, EmployeeCreationForm
)
from core.mixins import AdminRequiredMixin


class CustomLoginView(LoginView):
    form_class = LoginForm
    template_name = 'registration/login.html'
    redirect_authenticated_user = True

    def form_valid(self, form):
        user = form.get_user()
        user.login_attempts = 0
        user.locked_until = None
        user.save(update_fields=['login_attempts', 'locked_until'])
        messages.success(self.request, f'Bon retour, {user.display_name} !')
        return super().form_valid(form)

    def form_invalid(self, form):
        username = form.cleaned_data.get('username')
        if username:
            try:
                user = User.objects.get(username=username)
                user.login_attempts += 1
                if user.login_attempts >= 5:
                    user.locked_until = timezone.now() + timezone.timedelta(minutes=15)
                    messages.warning(self.request, 'Compte verrouillé pendant 15 minutes après plusieurs tentatives infructueuses.')
                user.save(update_fields=['login_attempts', 'locked_until'])
            except User.DoesNotExist:
                pass
        messages.error(self.request, "Identifiant ou mot de passe incorrect.")
        return super().form_invalid(form)


class LoginPortalView(TemplateView):
    """Landing page: 4 cards, one per UML actor — pick your space."""
    template_name = 'registration/login_portal.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('dashboard:index')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['next'] = self.request.GET.get('next', '')
        return ctx


class RoleSpecificLoginView(CustomLoginView):
    """Login page bound to a single role. Mismatched roles get rejected."""
    expected_role = None
    role_label = ''
    role_subtitle = ''
    role_icon = 'bi-person'
    role_color = 'primary'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['role_label'] = self.role_label
        ctx['role_subtitle'] = self.role_subtitle
        ctx['role_icon'] = self.role_icon
        ctx['role_color'] = self.role_color
        ctx['expected_role'] = self.expected_role
        return ctx

    def _role_matches(self, user):
        if self.expected_role == 'admin':
            return user.role == 'admin' or user.is_superuser
        return user.role == self.expected_role

    def form_valid(self, form):
        user = form.get_user()
        if not self._role_matches(user):
            form.add_error(
                None,
                f"Ce compte ne peut pas se connecter sur l'espace « {self.role_label} ». "
                f"Veuillez utiliser l'espace correspondant à votre rôle."
            )
            return self.form_invalid(form)
        return super().form_valid(form)


class ClientLoginView(RoleSpecificLoginView):
    expected_role = 'customer'
    role_label = 'Client'
    role_subtitle = 'Espace personnel — consulter mes comptes, virements, cartes et crédits'
    role_icon = 'bi-person-circle'
    role_color = 'primary'


class AgentLoginView(RoleSpecificLoginView):
    expected_role = 'employee'
    role_label = 'Agent bancaire'
    role_subtitle = 'Guichet — gérer clients, comptes et opérations courantes'
    role_icon = 'bi-person-badge'
    role_color = 'info'


class ChefAgenceLoginView(RoleSpecificLoginView):
    expected_role = 'chef_agence'
    role_label = "Chef d'agence"
    role_subtitle = "Piloter l'agence, superviser les équipes et valider les opérations sensibles"
    role_icon = 'bi-person-workspace'
    role_color = 'warning'


class AdminLoginView(RoleSpecificLoginView):
    expected_role = 'admin'
    role_label = 'Administrateur'
    role_subtitle = 'Administration système, rôles, audit, sauvegarde et reporting global'
    role_icon = 'bi-shield-lock'
    role_color = 'danger'


def logout_view(request):
    logout(request)
    messages.info(request, 'Vous avez été déconnecté avec succès.')
    return redirect('accounts:login')


class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = 'accounts/profile.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user'] = self.request.user
        return context


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserProfileForm
    template_name = 'accounts/profile_edit.html'
    success_url = reverse_lazy('accounts:profile')

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, 'Profil mis à jour avec succès.')
        return super().form_valid(form)


class CustomPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    form_class = CustomPasswordChangeForm
    template_name = 'accounts/password_change.html'
    success_url = reverse_lazy('accounts:profile')

    def form_valid(self, form):
        messages.success(self.request, 'Mot de passe modifié avec succès.')
        return super().form_valid(form)


class EmployeeCreateView(AdminRequiredMixin, CreateView):
    model = User
    form_class = EmployeeCreationForm
    template_name = 'accounts/employee_form.html'
    success_url = reverse_lazy('accounts:employee_list')

    def form_valid(self, form):
        messages.success(self.request, "Compte employé créé avec succès.")
        return super().form_valid(form)


class EmployeeListView(AdminRequiredMixin, TemplateView):
    template_name = 'accounts/employee_list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['employees'] = User.objects.filter(role__in=['admin', 'employee'])
        return context


class EmployeeDeactivateView(AdminRequiredMixin, TemplateView):
    def post(self, request, *args, **kwargs):
        user = User.objects.get(pk=kwargs['pk'])
        user.is_active = False
        user.save()
        messages.success(request, 'Employé désactivé.')
        return redirect('accounts:employee_list')


class EmployeeActivateView(AdminRequiredMixin, TemplateView):
    def post(self, request, *args, **kwargs):
        user = User.objects.get(pk=kwargs['pk'])
        user.is_active = True
        user.save()
        messages.success(request, 'Employé activé.')
        return redirect('accounts:employee_list')
