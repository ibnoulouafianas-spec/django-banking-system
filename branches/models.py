from django.conf import settings
from django.db import models


class Branch(models.Model):
    code = models.CharField(max_length=10, unique=True, verbose_name='Code agence')
    name = models.CharField(max_length=120, verbose_name="Nom de l'agence")
    address = models.TextField(blank=True, verbose_name='Adresse')
    city = models.CharField(max_length=80, blank=True, verbose_name='Ville')
    phone = models.CharField(max_length=30, blank=True, verbose_name='Téléphone')
    email = models.EmailField(blank=True, verbose_name='Email')
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='managed_branches',
        verbose_name="Chef d'agence"
    )
    is_active = models.BooleanField(default=True, verbose_name='Active')
    opened_at = models.DateTimeField(auto_now_add=True, verbose_name="Date d'ouverture")
    notes = models.TextField(blank=True, verbose_name='Notes')

    class Meta:
        verbose_name = 'Agence'
        verbose_name_plural = 'Agences'
        ordering = ['code']

    def __str__(self):
        return f"{self.code} – {self.name}"

    @property
    def current_employees(self):
        return self.employees.filter(is_current=True).select_related('employee__user')


class BranchEmployee(models.Model):
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name='employees', verbose_name='Agence')
    employee = models.ForeignKey(
        'employees.Employee', on_delete=models.CASCADE,
        related_name='branch_assignments', verbose_name='Employé'
    )
    role_at_branch = models.CharField(max_length=120, blank=True, verbose_name='Fonction')
    assigned_at = models.DateTimeField(auto_now_add=True, verbose_name="Date d'affectation")
    is_current = models.BooleanField(default=True, verbose_name='Affectation actuelle')

    class Meta:
        verbose_name = "Affectation d'agence"
        verbose_name_plural = "Affectations d'agence"
        ordering = ['-assigned_at']

    def __str__(self):
        return f"{self.employee} @ {self.branch}"
