from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from decimal import Decimal
from django.utils import timezone


class AccountType(models.Model):
    name = models.CharField(max_length=100, verbose_name='Nom du type de compte')
    code = models.CharField(max_length=20, unique=True, verbose_name='Code')
    description = models.TextField(blank=True, verbose_name='Description')
    minimum_balance = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal('0.00'),
        verbose_name='Solde minimum'
    )
    interest_rate = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal('0.00'),
        verbose_name="Taux d'intérêt (%)"
    )
    overdraft_limit = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal('0.00'),
        verbose_name='Découvert autorisé'
    )
    is_active = models.BooleanField(default=True, verbose_name='Actif')

    class Meta:
        verbose_name = 'Type de compte'
        verbose_name_plural = 'Types de compte'
        ordering = ['name']

    def __str__(self):
        return self.name


class BankAccount(models.Model):
    class AccountStatus(models.TextChoices):
        ACTIVE = 'active', 'Active'
        SUSPENDED = 'suspended', 'Suspendu'
        CLOSED = 'closed', 'Clôturé'
        DORMANT = 'dormant', 'Dormant'

    class Currency(models.TextChoices):
        MAD = 'MAD', 'Dirham marocain'
        EUR = 'EUR', 'Euro'
        USD = 'USD', 'Dollar américain'

    account_number = models.CharField(
        max_length=24, unique=True, verbose_name='Numéro de compte'
    )
    iban = models.CharField(max_length=34, unique=True, verbose_name='IBAN')
    customer = models.ForeignKey(
        'customers.Customer', on_delete=models.CASCADE,
        related_name='bank_accounts', verbose_name='Client'
    )
    account_type = models.ForeignKey(
        AccountType, on_delete=models.PROTECT,
        related_name='accounts', verbose_name='Type de compte'
    )
    balance = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='Solde'
    )
    currency = models.CharField(
        max_length=3, choices=Currency.choices,
        default=Currency.MAD, verbose_name='Devise'
    )
    status = models.CharField(
        max_length=20, choices=AccountStatus.choices,
        default=AccountStatus.ACTIVE, verbose_name='Statut'
    )
    opening_date = models.DateTimeField(auto_now_add=True, verbose_name="Date d'ouverture")
    closing_date = models.DateTimeField(null=True, blank=True, verbose_name='Date de clôture')
    suspended_date = models.DateTimeField(null=True, blank=True, verbose_name='Date de suspension')
    last_transaction_date = models.DateTimeField(null=True, blank=True, verbose_name='Dernière opération')
    overdraft_limit = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal('0.00'),
        verbose_name='Découvert autorisé'
    )
    monthly_fee = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00'),
        verbose_name='Frais mensuels'
    )
    is_joint_account = models.BooleanField(default=False, verbose_name='Compte joint')
    secondary_holders = models.ManyToManyField(
        'customers.Customer', blank=True, related_name='joint_accounts',
        verbose_name='Co-titulaires'
    )
    notes = models.TextField(blank=True, verbose_name='Notes')
    opened_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name='opened_accounts', verbose_name='Ouvert par'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Compte bancaire'
        verbose_name_plural = 'Comptes bancaires'
        ordering = ['-opening_date']
        indexes = [
            models.Index(fields=['account_number']),
            models.Index(fields=['iban']),
            models.Index(fields=['status']),
            models.Index(fields=['customer']),
        ]

    def __str__(self):
        return f"{self.account_number} - {self.customer.full_name} ({self.get_status_display()})"

    def can_withdraw(self, amount):
        if self.status != 'active':
            return False, "Le compte n'est pas actif."
        available_balance = self.balance + self.overdraft_limit
        if amount > available_balance:
            return False, 'Fonds insuffisants.'
        return True, 'Approuvée'

    def can_transfer(self, amount):
        return self.can_withdraw(amount)

    def deposit(self, amount, description=''):
        if self.status == 'closed':
            raise ValueError("Impossible d'effectuer un dépôt sur un compte clôturé.")
        self.balance += Decimal(str(amount))
        self.last_transaction_date = timezone.now()
        self.save(update_fields=['balance', 'last_transaction_date'])
        return self.balance

    def withdraw(self, amount):
        if self.status != 'active':
            raise ValueError("Le compte n'est pas actif.")
        amount = Decimal(str(amount))
        allowed, message = self.can_withdraw(amount)
        if not allowed:
            raise ValueError(message)
        self.balance -= amount
        self.last_transaction_date = timezone.now()
        self.save(update_fields=['balance', 'last_transaction_date'])
        return self.balance

    @property
    def is_active_account(self):
        return self.status == 'active'

    @property
    def formatted_balance(self):
        return f"{self.balance:,.2f} {self.currency}"
