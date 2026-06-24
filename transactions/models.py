from django.db import models, transaction as db_transaction
from django.conf import settings
from django.core.validators import MinValueValidator
from decimal import Decimal
from django.utils import timezone


class Transaction(models.Model):
    class TransactionType(models.TextChoices):
        DEPOSIT = 'deposit', 'Dépôt'
        WITHDRAWAL = 'withdrawal', 'Retrait'
        TRANSFER = 'transfer', 'Virement'
        PAYMENT = 'payment', 'Paiement'
        INTEREST = 'interest', 'Intérêts'
        FEE = 'fee', 'Frais'

    class TransactionStatus(models.TextChoices):
        PENDING = 'pending', 'En attente'
        COMPLETED = 'completed', 'Finalisée'
        FAILED = 'failed', 'Échouée'
        CANCELLED = 'cancelled', 'Annulée'
        REVERSED = 'reversed', 'Inversée'

    transaction_id = models.CharField(
        max_length=50, unique=True, verbose_name="Identifiant d'opération"
    )
    transaction_type = models.CharField(
        max_length=20, choices=TransactionType.choices,
        verbose_name="Type d'opération"
    )
    source_account = models.ForeignKey(
        'bank_accounts.BankAccount', on_delete=models.PROTECT,
        related_name='outgoing_transactions', null=True, blank=True,
        verbose_name='Compte source'
    )
    destination_account = models.ForeignKey(
        'bank_accounts.BankAccount', on_delete=models.PROTECT,
        related_name='incoming_transactions', null=True, blank=True,
        verbose_name='Compte destinataire'
    )
    customer = models.ForeignKey(
        'customers.Customer', on_delete=models.PROTECT,
        related_name='transactions', null=True, blank=True,
        verbose_name='Client'
    )
    amount = models.DecimalField(
        max_digits=15, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Montant'
    )
    balance_before = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True,
        verbose_name='Solde avant'
    )
    balance_after = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True,
        verbose_name='Solde après'
    )
    status = models.CharField(
        max_length=20, choices=TransactionStatus.choices,
        default=TransactionStatus.PENDING, verbose_name='Statut'
    )
    description = models.TextField(blank=True, verbose_name='Description')
    reference = models.CharField(max_length=100, blank=True, verbose_name='Référence')
    fee_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00'),
        verbose_name='Montant des frais'
    )
    fee_accounted = models.BooleanField(default=False, verbose_name='Frais comptabilisés')
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name='processed_transactions',
        verbose_name='Traité par'
    )
    failure_reason = models.TextField(blank=True, verbose_name="Motif d'échec")
    ip_address = models.GenericIPAddressField(blank=True, null=True, verbose_name='Adresse IP')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Date de création')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Mis à jour le')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='Date de finalisation')

    class Meta:
        verbose_name = 'Opération'
        verbose_name_plural = 'Opérations'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['transaction_id']),
            models.Index(fields=['transaction_type']),
            models.Index(fields=['status']),
            models.Index(fields=['source_account']),
            models.Index(fields=['destination_account']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"{self.transaction_id} - {self.get_transaction_type_display()} - {self.amount}"

    def process(self):
        if self.status != 'pending':
            raise ValueError("L'opération n'est pas en attente.")

        self.ip_address = None

        try:
            with db_transaction.atomic():
                if self.transaction_type == 'deposit':
                    self._process_deposit()
                elif self.transaction_type == 'withdrawal':
                    self._process_withdrawal()
                elif self.transaction_type == 'transfer':
                    self._process_transfer()
                elif self.transaction_type == 'payment':
                    self._process_payment()
                else:
                    raise ValueError(f"Type d'opération inconnu : {self.transaction_type}")

                self.status = 'completed'
                self.completed_at = timezone.now()
                self.save()

        except Exception as e:
            self.status = 'failed'
            self.failure_reason = str(e)
            self.save()
            raise

        return self

    def _process_deposit(self):
        if not self.destination_account:
            raise ValueError('Le compte destinataire est requis pour un dépôt.')
        self.balance_before = self.destination_account.balance
        self.destination_account.balance += self.amount
        self.destination_account.last_transaction_date = timezone.now()
        self.destination_account.save(update_fields=['balance', 'last_transaction_date'])
        self.balance_after = self.destination_account.balance
        self.customer = self.destination_account.customer

    def _process_withdrawal(self):
        if not self.source_account:
            raise ValueError('Le compte source est requis pour un retrait.')
        allowed, message = self.source_account.can_withdraw(self.amount)
        if not allowed:
            raise ValueError(message)
        self.balance_before = self.source_account.balance
        self.source_account.balance -= self.amount
        self.source_account.last_transaction_date = timezone.now()
        self.source_account.save(update_fields=['balance', 'last_transaction_date'])
        self.balance_after = self.source_account.balance
        self.customer = self.source_account.customer

    def _process_transfer(self):
        if not self.source_account or not self.destination_account:
            raise ValueError('Les comptes source et destinataire sont requis pour un virement.')
        if self.source_account == self.destination_account:
            raise ValueError('Impossible de virer vers le même compte.')
        allowed, message = self.source_account.can_transfer(self.amount)
        if not allowed:
            raise ValueError(message)

        self.balance_before = self.source_account.balance
        self.source_account.balance -= self.amount
        self.source_account.last_transaction_date = timezone.now()
        self.source_account.save(update_fields=['balance', 'last_transaction_date'])

        self.destination_account.balance += self.amount
        self.destination_account.last_transaction_date = timezone.now()
        self.destination_account.save(update_fields=['balance', 'last_transaction_date'])

        self.balance_after = self.source_account.balance
        self.customer = self.source_account.customer

    def _process_payment(self):
        self._process_transfer()


from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender='transactions.Transaction')
def notify_transaction(sender, instance, created, **kwargs):
    """Notify the customer when a transaction completes."""
    if instance.status != 'completed':
        return
    customer = instance.customer
    if customer and customer.user:
        from core.utils import notify
        type_label = instance.get_transaction_type_display()
        notify(customer.user, f"{type_label} de {instance.amount:,.2f} MAD effectué(e) — {instance.transaction_id}")


@receiver(post_save, sender='transactions.TransactionApproval')
def notify_approval(sender, instance, created, **kwargs):
    if created and instance.status == 'pending':
        from core.utils import notify_role
        notify_role(
            'chef_agence',
            f"Validation requise: {instance.transaction.get_transaction_type_display()} "
            f"de {instance.transaction.amount:,.2f} MAD"
        )
        return
    # Notify requester when decided
    if instance.status in ('approved', 'rejected') and instance.requested_by:
        from core.utils import notify
        label = "approuvée" if instance.status == 'approved' else "rejetée"
        notify(instance.requested_by, f"Votre opération {instance.transaction.transaction_id} a été {label}.")


class TransactionFee(models.Model):
    transaction_type = models.CharField(
        max_length=20, choices=Transaction.TransactionType.choices,
        verbose_name="Type d'opération"
    )
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'), verbose_name='Pourcentage')
    fixed_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='Montant fixe')
    min_fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='Frais minimum')
    max_fee = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='Frais maximum')
    is_active = models.BooleanField(default=True, verbose_name='Actif')

    class Meta:
        verbose_name = "Frais d'opération"
        verbose_name_plural = "Frais d'opérations"

    def __str__(self):
        return f"Frais — {self.get_transaction_type_display()}"


class TransactionApproval(models.Model):
    """Workflow for sensitive operations that require chef d'agence validation."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'En attente'
        APPROVED = 'approved', 'Approuvée'
        REJECTED = 'rejected', 'Rejetée'

    transaction = models.OneToOneField(
        'transactions.Transaction', on_delete=models.CASCADE,
        related_name='approval', verbose_name='Opération'
    )
    required_role = models.CharField(max_length=20, default='chef_agence', verbose_name='Rôle requis')
    threshold_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal('0.00'),
        verbose_name='Seuil déclencheur'
    )
    reason = models.TextField(blank=True, verbose_name='Justification')
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
        related_name='requested_approvals', verbose_name='Demandeur'
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='decided_approvals', verbose_name='Décideur'
    )
    decision_notes = models.TextField(blank=True, verbose_name='Notes de décision')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, verbose_name='Statut')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Date de demande')
    decided_at = models.DateTimeField(null=True, blank=True, verbose_name='Date de décision')

    class Meta:
        verbose_name = "Validation d'opération"
        verbose_name_plural = "Validations d'opérations"
        ordering = ['-created_at']

    def __str__(self):
        return f"Validation {self.transaction.transaction_id} ({self.get_status_display()})"


SENSITIVE_AMOUNT_THRESHOLD = Decimal('50000.00')


def needs_sensitive_validation(amount, transaction_type):
    """A transaction needs chef d'agence approval if it's a transfer/withdrawal above the threshold."""
    if transaction_type not in ('withdrawal', 'transfer', 'payment'):
        return False
    return Decimal(str(amount)) >= SENSITIVE_AMOUNT_THRESHOLD


class StandingOrder(models.Model):
    customer = models.ForeignKey(
        'customers.Customer', on_delete=models.CASCADE,
        related_name='standing_orders', verbose_name='Client'
    )
    source_account = models.ForeignKey(
        'bank_accounts.BankAccount', on_delete=models.CASCADE,
        related_name='standing_orders_out', verbose_name='Compte source'
    )
    destination_account = models.ForeignKey(
        'bank_accounts.BankAccount', on_delete=models.CASCADE,
        related_name='standing_orders_in', verbose_name='Compte destinataire'
    )
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='Montant')
    frequency = models.CharField(max_length=20, choices=[
        ('daily', 'Quotidienne'),
        ('weekly', 'Hebdomadaire'),
        ('monthly', 'Mensuelle'),
        ('yearly', 'Annuelle'),
    ], verbose_name='Fréquence')
    next_execution = models.DateTimeField(verbose_name='Prochaine exécution')
    is_active = models.BooleanField(default=True, verbose_name='Actif')
    description = models.TextField(blank=True, verbose_name='Description')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Date de création')

    class Meta:
        verbose_name = 'Ordre permanent'
        verbose_name_plural = 'Ordres permanents'

    def __str__(self):
        return f"Ordre permanent : {self.amount} depuis {self.source_account}"
