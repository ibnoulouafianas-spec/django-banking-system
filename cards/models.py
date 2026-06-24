import random
import string
from datetime import date
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone


def generate_card_number():
    while True:
        number = ''.join(random.choices(string.digits, k=16))
        if not BankCard.objects.filter(card_number=number).exists():
            return number


def generate_cvv():
    return ''.join(random.choices(string.digits, k=3))


def default_expiry():
    today = date.today()
    return date(today.year + 4, today.month, 1)


class BankCard(models.Model):
    class CardType(models.TextChoices):
        DEBIT = 'debit', 'Carte de débit'
        CREDIT = 'credit', 'Carte de crédit'
        PREPAID = 'prepaid', 'Carte prépayée'

    class Network(models.TextChoices):
        VISA = 'visa', 'Visa'
        MASTERCARD = 'mastercard', 'Mastercard'
        AMEX = 'amex', 'American Express'
        CMI = 'cmi', 'CMI'

    class Status(models.TextChoices):
        PENDING = 'pending', 'En attente'
        ACTIVE = 'active', 'Active'
        BLOCKED = 'blocked', 'Bloquée'
        EXPIRED = 'expired', 'Expirée'
        CANCELLED = 'cancelled', 'Annulée'

    account = models.ForeignKey(
        'bank_accounts.BankAccount', on_delete=models.CASCADE,
        related_name='cards', verbose_name='Compte associé'
    )
    card_number = models.CharField(max_length=16, unique=True, verbose_name='Numéro de carte')
    holder_name = models.CharField(max_length=200, verbose_name='Titulaire')
    card_type = models.CharField(max_length=20, choices=CardType.choices, default=CardType.DEBIT, verbose_name='Type')
    network = models.CharField(max_length=20, choices=Network.choices, default=Network.VISA, verbose_name='Réseau')
    expiry_date = models.DateField(verbose_name="Date d'expiration")
    cvv = models.CharField(max_length=4, verbose_name='CVV')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, verbose_name='Statut')
    daily_withdrawal_limit = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('5000.00'),
        verbose_name='Plafond de retrait journalier'
    )
    monthly_payment_limit = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('30000.00'),
        verbose_name='Plafond de paiement mensuel'
    )
    issued_at = models.DateTimeField(auto_now_add=True, verbose_name="Date d'émission")
    activated_at = models.DateTimeField(null=True, blank=True, verbose_name="Date d'activation")
    blocked_at = models.DateTimeField(null=True, blank=True, verbose_name='Date de blocage')
    block_reason = models.CharField(max_length=200, blank=True, verbose_name='Motif de blocage')
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='issued_cards', verbose_name='Émise par'
    )

    class Meta:
        verbose_name = 'Carte bancaire'
        verbose_name_plural = 'Cartes bancaires'
        ordering = ['-issued_at']

    def __str__(self):
        return f"{self.masked_number} – {self.holder_name}"

    def save(self, *args, **kwargs):
        if not self.card_number:
            self.card_number = generate_card_number()
        if not self.cvv:
            self.cvv = generate_cvv()
        if not self.expiry_date:
            self.expiry_date = default_expiry()
        super().save(*args, **kwargs)

    @property
    def masked_number(self):
        n = self.card_number or ''
        if len(n) >= 16:
            return f"**** **** **** {n[-4:]}"
        return n

    @property
    def is_expired(self):
        return self.expiry_date and self.expiry_date < date.today()

    def activate(self):
        self.status = self.Status.ACTIVE
        self.activated_at = timezone.now()
        self.save(update_fields=['status', 'activated_at'])

    def block(self, reason=''):
        self.status = self.Status.BLOCKED
        self.block_reason = reason[:200]
        self.blocked_at = timezone.now()
        self.save(update_fields=['status', 'block_reason', 'blocked_at'])

    def unblock(self):
        self.status = self.Status.ACTIVE
        self.block_reason = ''
        self.blocked_at = None
        self.save(update_fields=['status', 'block_reason', 'blocked_at'])


from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender='cards.BankCard')
def notify_card_status(sender, instance, created, **kwargs):
    from core.utils import notify
    customer_user = instance.account.customer.user if instance.account and instance.account.customer else None
    if not customer_user:
        return
    if created:
        notify(customer_user, f"Une nouvelle carte {instance.get_card_type_display()} a été émise: {instance.masked_number}.")
    elif instance.status == 'blocked':
        notify(customer_user, f"Votre carte {instance.masked_number} a été bloquée. Motif: {instance.block_reason or '—'}.")
    elif instance.status == 'active' and instance.activated_at:
        # Only notify on activation transition (rough heuristic — fine for first activation)
        pass


@receiver(post_save, sender='cards.CardBlockRequest')
def notify_block_request(sender, instance, created, **kwargs):
    if not created:
        return
    from core.utils import notify_role
    notify_role(
        'employee',
        f"Demande de blocage de carte {instance.card.masked_number} — motif: {instance.get_reason_display()}"
    )


class CardBlockRequest(models.Model):
    class Reason(models.TextChoices):
        LOST = 'lost', 'Perdue'
        STOLEN = 'stolen', 'Volée'
        DAMAGED = 'damaged', 'Endommagée'
        FRAUD = 'fraud', 'Fraude suspectée'
        OTHER = 'other', 'Autre'

    class Status(models.TextChoices):
        PENDING = 'pending', 'En attente'
        PROCESSED = 'processed', 'Traitée'
        REJECTED = 'rejected', 'Rejetée'

    card = models.ForeignKey(BankCard, on_delete=models.CASCADE, related_name='block_requests', verbose_name='Carte')
    reason = models.CharField(max_length=20, choices=Reason.choices, default=Reason.OTHER, verbose_name='Motif')
    description = models.TextField(blank=True, verbose_name='Description')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, verbose_name='Statut')
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
        related_name='card_block_requests', verbose_name='Demandeur'
    )
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='processed_card_blocks', verbose_name='Traité par'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Date de création')
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name='Date de traitement')

    class Meta:
        verbose_name = 'Demande de blocage'
        verbose_name_plural = 'Demandes de blocage'
        ordering = ['-created_at']

    def __str__(self):
        return f"Blocage {self.card.masked_number} ({self.get_status_display()})"
