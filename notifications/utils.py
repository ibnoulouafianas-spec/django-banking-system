from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags


def send_transaction_notification(transaction, recipient_email):
    subject = f'Transaction Confirmation - {transaction.transaction_id}'
    html_message = render_to_string('emails/transaction_notification.html', {
        'transaction': transaction,
        'type_display': transaction.get_transaction_type_display(),
        'status_display': transaction.get_status_display(),
    })
    plain_message = strip_tags(html_message)

    send_mail(
        subject=subject,
        message=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[recipient_email],
        html_message=html_message,
        fail_silently=True,
    )


def send_account_notification(account, recipient_email, action):
    subject = f'Account Update - {account.account_number}'
    html_message = render_to_string('emails/account_notification.html', {
        'account': account,
        'action': action,
        'customer': account.customer,
    })
    plain_message = strip_tags(html_message)

    send_mail(
        subject=subject,
        message=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[recipient_email],
        html_message=html_message,
        fail_silently=True,
    )


def get_unread_count(user):
    from core.models import Notification
    if user.is_authenticated:
        return Notification.objects.filter(user=user, is_read=False).count()
    return 0


class NotificationService:
    @staticmethod
    def send_transaction_alert(transaction):
        if transaction.customer and transaction.customer.email:
            send_transaction_notification(transaction, transaction.customer.email)

    @staticmethod
    def send_account_alert(account, action):
        if account.customer and account.customer.email:
            send_account_notification(account, account.customer.email, action)

    @staticmethod
    def send_deposit_confirmation(transaction, account, amount):
        if account.customer and account.customer.email:
            subject = f'Deposit Confirmation - {amount:,.2f} MAD'
            html_message = render_to_string('emails/deposit_confirmation.html', {
                'transaction': transaction,
                'account': account,
                'amount': amount,
                'customer': account.customer,
            })
            plain_message = strip_tags(html_message)
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[account.customer.email],
                html_message=html_message,
                fail_silently=True,
            )
