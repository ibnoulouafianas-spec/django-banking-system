from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def role_required(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('accounts:login')
            if request.user.role in allowed_roles or request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            messages.error(request, "Vous n'avez pas les autorisations pour effectuer cette action.")
            return redirect('dashboard:index')
        return _wrapped_view
    return decorator


def admin_required(view_func):
    return role_required('admin')(view_func)


def employee_required(view_func):
    return role_required('admin', 'chef_agence', 'employee')(view_func)


def chef_agence_required(view_func):
    return role_required('admin', 'chef_agence')(view_func)


def prevent_demo_mode(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_demo:
            messages.warning(request, "Cette action n'est pas disponible en mode démo.")
            return redirect('dashboard:index')
        return view_func(request, *args, **kwargs)
    return _wrapped_view
