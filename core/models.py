from django.db import models
from django.conf import settings


class AuditLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, verbose_name='Utilisateur')
    action = models.CharField(max_length=255, verbose_name='Action')
    ip_address = models.GenericIPAddressField(blank=True, null=True, verbose_name='Adresse IP')
    details = models.TextField(blank=True, verbose_name='Détails')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='Date/Heure')

    class Meta:
        verbose_name = 'Journal d\'audit'
        verbose_name_plural = 'Journaux d\'audit'
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.user} - {self.action} - {self.timestamp}"


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications', verbose_name='Utilisateur')
    message = models.CharField(max_length=255, verbose_name='Message')
    is_read = models.BooleanField(default=False, verbose_name='Lu')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Date de création')

    class Meta:
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
        ordering = ['-created_at']

    def __str__(self):
        return self.message


class Permission(models.Model):
    code = models.CharField(max_length=80, unique=True, verbose_name='Code')
    name = models.CharField(max_length=120, verbose_name='Nom')
    category = models.CharField(max_length=80, blank=True, verbose_name='Catégorie')
    description = models.TextField(blank=True, verbose_name='Description')

    class Meta:
        verbose_name = 'Permission'
        verbose_name_plural = 'Permissions'
        ordering = ['category', 'code']

    def __str__(self):
        return f"{self.category} – {self.name}" if self.category else self.name


class Role(models.Model):
    code = models.CharField(max_length=30, unique=True, verbose_name='Code')
    name = models.CharField(max_length=120, verbose_name='Nom')
    description = models.TextField(blank=True, verbose_name='Description')
    is_system = models.BooleanField(default=False, verbose_name='Rôle système')
    permissions = models.ManyToManyField(
        Permission, blank=True, related_name='roles', verbose_name='Permissions'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Rôle'
        verbose_name_plural = 'Rôles'
        ordering = ['code']

    def __str__(self):
        return self.name


class SystemConfig(models.Model):
    key = models.CharField(max_length=100, unique=True, verbose_name='Clé')
    value = models.TextField(blank=True, verbose_name='Valeur')
    description = models.CharField(max_length=255, blank=True, verbose_name='Description')
    category = models.CharField(max_length=60, blank=True, verbose_name='Catégorie')
    is_sensitive = models.BooleanField(default=False, verbose_name='Donnée sensible')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Modifié le')
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, verbose_name='Modifié par'
    )

    class Meta:
        verbose_name = 'Paramètre système'
        verbose_name_plural = 'Paramètres système'
        ordering = ['category', 'key']

    def __str__(self):
        return self.key


class BackupRecord(models.Model):
    class Status(models.TextChoices):
        SUCCESS = 'success', 'Succès'
        FAILED = 'failed', 'Échec'
        PENDING = 'pending', 'En cours'

    filename = models.CharField(max_length=255, verbose_name='Nom du fichier')
    file_path = models.CharField(max_length=512, blank=True, verbose_name='Chemin')
    size_bytes = models.BigIntegerField(default=0, verbose_name='Taille (octets)')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, verbose_name='Statut')
    message = models.TextField(blank=True, verbose_name='Message')
    initiated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
        related_name='backups', verbose_name='Initiée par'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Démarrée le')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='Terminée le')

    class Meta:
        verbose_name = 'Sauvegarde'
        verbose_name_plural = 'Sauvegardes'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.filename} ({self.get_status_display()})"
