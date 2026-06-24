from django.db import models
from django.conf import settings
from core.utils import generate_employee_id


class Employee(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Actif'
        INACTIVE = 'inactive', 'Inactif'
        SUSPENDED = 'suspended', 'Suspendu'

    employee_id = models.CharField(
        max_length=20, unique=True, default=generate_employee_id,
        verbose_name='Matricule'
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='employee_profile', verbose_name='Utilisateur'
    )
    position = models.CharField(max_length=200, verbose_name='Poste')
    department = models.CharField(max_length=200, blank=True, verbose_name='Département')
    hire_date = models.DateField(auto_now_add=True, verbose_name="Date d'embauche")
    salary = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        verbose_name='Salaire'
    )
    status = models.CharField(
        max_length=20, choices=Status.choices,
        default=Status.ACTIVE, verbose_name='Statut'
    )
    can_process_transactions = models.BooleanField(default=True, verbose_name='Traiter les opérations')
    can_open_accounts = models.BooleanField(default=True, verbose_name='Ouvrir des comptes')
    can_manage_customers = models.BooleanField(default=True, verbose_name='Gérer les clients')
    can_view_reports = models.BooleanField(default=True, verbose_name='Consulter les rapports')
    max_transaction_limit = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True,
        verbose_name='Limite max par opération'
    )
    notes = models.TextField(blank=True, verbose_name='Notes')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name='created_employees', verbose_name='Créé par'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Employé'
        verbose_name_plural = 'Employés'
        ordering = ['-hire_date']

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.position} ({self.employee_id})"

    @property
    def full_name(self):
        return self.user.get_full_name()

    @property
    def email(self):
        return self.user.email

    @property
    def phone(self):
        return self.user.phone
