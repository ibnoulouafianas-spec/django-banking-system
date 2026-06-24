from django.db import models
from django.conf import settings
from django.core.validators import RegexValidator


class Customer(models.Model):
    GENDER_CHOICES = [
        ('M', 'Homme'),
        ('F', 'Femme'),
    ]
    PROFESSION_CHOICES = [
        ('student', 'Étudiant'),
        ('engineer', 'Ingénieur'),
        ('doctor', 'Médecin'),
        ('teacher', 'Enseignant'),
        ('lawyer', 'Avocat'),
        ('businessman', "Homme d'affaires"),
        ('freelancer', 'Indépendant'),
        ('retired', 'Retraité'),
        ('other', 'Autre'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='customer_profile',
        verbose_name='Compte utilisateur'
    )
    full_name = models.CharField(max_length=255, verbose_name='Nom complet')
    cin = models.CharField(
        max_length=20, unique=True, verbose_name="CIN / Carte d'identité nationale",
        validators=[RegexValidator(r'^[A-Z0-9]+$', 'Seuls les lettres majuscules et les chiffres sont autorisés.')]
    )
    date_of_birth = models.DateField(verbose_name='Date de naissance')
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, verbose_name='Genre')
    address = models.TextField(verbose_name='Adresse')
    phone = models.CharField(max_length=20, verbose_name='Numéro de téléphone')
    email = models.EmailField(verbose_name='Adresse e-mail')
    profession = models.CharField(max_length=200, blank=True, verbose_name='Profession')
    nationality = models.CharField(max_length=100, default='Marocaine', verbose_name='Nationalité')
    registration_date = models.DateTimeField(auto_now_add=True, verbose_name="Date d'inscription")
    profile_picture = models.ImageField(
        upload_to='profiles/', blank=True, null=True, verbose_name='Photo de profil'
    )
    identity_document = models.FileField(
        upload_to='documents/', blank=True, null=True, verbose_name="Pièce d'identité"
    )
    is_active = models.BooleanField(default=True, verbose_name='Actif')
    is_vip = models.BooleanField(default=False, verbose_name='Client VIP')
    vip_tier = models.CharField(
        max_length=20, blank=True, default='',
        choices=[('gold', 'Gold'), ('platinum', 'Platinum'), ('diamond', 'Diamond')],
        verbose_name='Niveau VIP'
    )
    vip_notes = models.TextField(blank=True, verbose_name='Notes relation VIP')
    relationship_manager = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='vip_customers',
        verbose_name='Conseiller dédié'
    )
    notes = models.TextField(blank=True, verbose_name='Notes internes')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name='created_customers', verbose_name='Créé par'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Client'
        verbose_name_plural = 'Clients'
        ordering = ['-registration_date']
        indexes = [
            models.Index(fields=['cin']),
            models.Index(fields=['full_name']),
            models.Index(fields=['email']),
            models.Index(fields=['is_active']),
        ]

    def __str__(self):
        return f"{self.full_name} ({self.cin})"

    @property
    def age(self):
        from datetime import date
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )

    @property
    def account_count(self):
        return self.bank_accounts.count()

    @property
    def total_balance(self):
        from django.db.models import Sum
        result = self.bank_accounts.exclude(status='closed').aggregate(
            total=Sum('balance')
        )['total']
        return result or 0


class Demand(models.Model):
    class DemandType(models.TextChoices):
        ACCOUNT_OPENING = 'account_opening', 'Ouverture de compte'
        CHECKBOOK = 'checkbook', 'Demande de chéquier'
        CREDIT = 'credit', 'Demande de crédit'
        CARD = 'card', 'Demande de carte bancaire'
        OTHER = 'other', 'Autre demande'

    class Status(models.TextChoices):
        PENDING = 'pending', 'En cours'
        APPROVED = 'approved', 'Approuvée'
        REJECTED = 'rejected', 'Rejetée'

    customer = models.ForeignKey(
        'customers.Customer', on_delete=models.CASCADE,
        related_name='demands', verbose_name='Client'
    )
    demand_type = models.CharField(
        max_length=50, choices=DemandType.choices,
        default=DemandType.OTHER, verbose_name='Type de demande'
    )
    title = models.CharField(max_length=200, verbose_name='Titre')
    description = models.TextField(verbose_name='Description')
    status = models.CharField(
        max_length=20, choices=Status.choices,
        default=Status.PENDING, verbose_name='Statut'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Date de création')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Dernière mise à jour')

    class Meta:
        verbose_name = 'Demande'
        verbose_name_plural = 'Demandes'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_demand_type_display()} - {self.customer.full_name} ({self.status})"

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model

@receiver(post_save, sender=Demand)
def notify_new_demand(sender, instance, created, **kwargs):
    if created:
        from core.models import Notification
        User = get_user_model()
        
        # Notify the customer that their demand was created
        if instance.customer and instance.customer.user:
            Notification.objects.create(
                user=instance.customer.user,
                message=f"Votre demande '{instance.get_demand_type_display()}' a été créée avec succès."
            )
        
        # Notify admins
        for admin in User.objects.filter(is_superuser=True):
            Notification.objects.create(
                user=admin,
                message=f"Nouvelle demande '{instance.get_demand_type_display()}' soumise par {instance.customer.full_name}."
            )
