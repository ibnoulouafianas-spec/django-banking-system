import re
import time
from django.utils import timezone
from django.shortcuts import redirect
from django.contrib import messages
from django.conf import settings


class BankingSecurityMiddleware:
    SENSITIVE_PATHS = [
        r'^/transactions/(?!virement/)',
        r'^/customers/\d+/delete',
        r'^/bank-accounts/\d+/close',
        r'^/employees/',
    ]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and request.method in ('POST', 'PUT', 'DELETE'):
            for pattern in self.SENSITIVE_PATHS:
                if re.match(pattern, request.path):
                    if not request.user.role in ('admin', 'chef_agence', 'employee'):
                        messages.error(request, 'Security: insufficient permissions for this action.')
                        return redirect('dashboard:index')

        response = self.get_response(request)

        if request.user.is_authenticated:
            response['X-Frame-Options'] = 'DENY'
            response['X-Content-Type-Options'] = 'nosniff'
            response['Referrer-Policy'] = 'strict-origin-when-cross-origin'

        return response


class AuditLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.start_time = time.time()
        response = self.get_response(request)

        if request.user.is_authenticated and request.method == 'POST':
            sensitive_actions = [
                'login', 'logout', 'password_change',
                'customer/add', 'customer/delete',
                'account/open', 'account/close',
                'transaction/create',
                'employee/add', 'employee/delete',
            ]
            path = request.path.lower()
            if any(action in path for action in sensitive_actions):
                from core.models import AuditLog
                AuditLog.objects.create(
                    user=request.user,
                    action=f"{request.method} {request.path}",
                    ip_address=self.get_client_ip(request),
                    details=f"Method: {request.method}, Path: {request.path}, Status: {response.status_code}"
                )
        return response

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '')
