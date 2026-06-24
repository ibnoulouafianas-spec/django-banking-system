from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', _('Administrateur')
        CHEF_AGENCE = 'chef_agence', _("Chef d'agence")
        EMPLOYEE = 'employee', _('Employé')
        CUSTOMER = 'customer', _('Client')

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CUSTOMER,
        verbose_name='Rôle'
    )
    phone = models.CharField(max_length=20, blank=True, verbose_name='Téléphone')
    profile_picture = models.ImageField(
        upload_to='profiles/', blank=True, null=True, verbose_name='Photo de profil'
    )
    is_demo = models.BooleanField(default=False, verbose_name='Compte de démo')
    locked_until = models.DateTimeField(null=True, blank=True, verbose_name='Verrouillé jusqu\'à')
    login_attempts = models.IntegerField(default=0, verbose_name='Tentatives de connexion')
    two_factor_enabled = models.BooleanField(default=False, verbose_name='2FA activé')
    last_activity = models.DateTimeField(auto_now=True, verbose_name='Dernière activité')

    class Meta:
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'
        ordering = ['-date_joined']

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def is_admin(self):
        return self.role == 'admin' or self.is_superuser

    @property
    def is_chef_agence(self):
        return self.role in ('admin', 'chef_agence')

    @property
    def is_employee(self):
        return self.role in ('admin', 'chef_agence', 'employee')

    @property
    def display_name(self):
        return self.get_full_name() or self.username
