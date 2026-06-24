from banking_project.settings import SESSION_COOKIE_AGE


def banking_context(request):
    context = {
        'APP_NAME': 'Banking Agency System',
        'AGENCY_NAME': 'Agence Bancaire',
        'CURRENT_YEAR': 2026,
        'SESSION_TIMEOUT_MINUTES': SESSION_COOKIE_AGE // 60,
    }
    if request.user.is_authenticated:
        from django.db.models import Sum
        from notifications.utils import get_unread_count
        context['unread_notifications'] = get_unread_count(request.user)
        from core.models import Notification
        context['recent_notifications'] = Notification.objects.filter(user=request.user).order_by('-created_at')[:5]
    return context
