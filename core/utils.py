import uuid
import random
import string
from decimal import Decimal
from datetime import datetime, timedelta
from django.utils import timezone


def generate_account_number():
    prefix = 'MA'
    country_code = '001'
    bank_code = 'BANK'
    branch_code = 'AG01'
    unique = ''.join(random.choices(string.digits, k=13))
    raw = f"{prefix}{country_code}{bank_code}{branch_code}{unique}"
    return raw[:24]


def generate_transaction_id():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    unique = uuid.uuid4().hex[:8].upper()
    return f'TXN-{timestamp}-{unique}'


def generate_employee_id():
    prefix = 'EMP'
    unique = ''.join(random.choices(string.digits + string.ascii_uppercase, k=6))
    return f'{prefix}{unique}'


def calculate_iban_checksum(bban):
    country_code = 'MA00'
    full_string = bban + country_code
    numeric_string = ''
    for char in full_string:
        if char.isdigit():
            numeric_string += char
        else:
            numeric_string += str(ord(char.upper()) - ord('A') + 10)
    
    iban_digits = int(numeric_string) % 97
    checksum = 98 - iban_digits
    return f'{checksum:02d}'


def generate_full_iban():
    country = 'MA'
    bban = ''.join(random.choices(string.digits + string.ascii_uppercase, k=24))
    checksum = calculate_iban_checksum(bban)
    return f'{country}{checksum}{bban}'


def notify(user, message, link=''):
    """Create a notification for a user. Safe to call from anywhere."""
    if not user or not getattr(user, 'is_authenticated', False):
        return None
    from core.models import Notification
    text = message[:255] if link else message[:255]
    return Notification.objects.create(user=user, message=text, is_read=False)


def notify_role(role, message):
    """Notify every active user with the given role."""
    from django.contrib.auth import get_user_model
    U = get_user_model()
    qs = U.objects.filter(is_active=True, role=role)
    objs = []
    from core.models import Notification
    for u in qs:
        objs.append(Notification(user=u, message=message[:255]))
    if objs:
        Notification.objects.bulk_create(objs)
    return len(objs)


def format_currency(amount):
    if amount is None:
        amount = Decimal('0.00')
    return f"{amount:,.2f} MAD"


def get_dashboard_stats():
    from django.contrib.auth import get_user_model
    from django.db.models import Sum
    User = get_user_model()
    from customers.models import Customer
    from bank_accounts.models import BankAccount
    from transactions.models import Transaction

    total_customers = Customer.objects.filter(is_active=True).count()
    total_accounts = BankAccount.objects.exclude(status='closed').count()
    total_deposits = Transaction.objects.filter(
        transaction_type='deposit', status='completed'
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    total_withdrawals = Transaction.objects.filter(
        transaction_type='withdrawal', status='completed'
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    total_transfers = Transaction.objects.filter(
        transaction_type='transfer', status='completed'
    ).count()

    return {
        'total_customers': total_customers,
        'total_accounts': total_accounts,
        'total_deposits': total_deposits,
        'total_withdrawals': total_withdrawals,
        'total_transfers': total_transfers,
    }
