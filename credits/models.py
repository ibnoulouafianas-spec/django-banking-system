import uuid
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone


class CreditProduct(models.Model):
    name = models.CharField(max_length=120, unique=True, verbose_name='Produit')
    code = models.CharField(max_length=20, unique=True, verbose_name='Code')
    description = models.TextField(blank=True, verbose_name='Description')
    min_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('1000.00'), verbose_name='Montant min')
    max_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('500000.00'), verbose_name='Montant max')
    min_duration_months = models.PositiveIntegerField(default=6, verbose_name='Durée min (mois)')
    max_duration_months = models.PositiveIntegerField(default=240, verbose_name='Durée max (mois)')
    base_interest_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('5.00'), verbose_name='Taux annuel (%)')
    requires_collateral = models.BooleanField(default=False, verbose_name='Garantie requise')
    is_active = models.BooleanField(default=True, verbose_name='Actif')

    class Meta:
        verbose_name = 'Produit de crédit'
        verbose_name_plural = 'Produits de crédit'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class CreditApplication(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = 'submitted', 'Soumise'
        UNDER_REVIEW = 'under_review', 'En analyse'
        ANALYZED = 'analyzed', 'Analysée'
        APPROVED = 'approved', 'Approuvée'
        REJECTED = 'rejected', 'Rejetée'
        DISBURSED = 'disbursed', 'Débloquée'
        CANCELLED = 'cancelled', 'Annulée'

    class EmploymentType(models.TextChoices):
        SALARIED = 'salaried', 'Salarié'
        CIVIL_SERVANT = 'civil_servant', 'Fonctionnaire'
        SELF_EMPLOYED = 'self_employed', 'Indépendant'
        RETIRED = 'retired', 'Retraité'
        OTHER = 'other', 'Autre'

    reference = models.CharField(max_length=30, unique=True, blank=True, verbose_name='Référence')
    customer = models.ForeignKey(
        'customers.Customer', on_delete=models.CASCADE,
        related_name='credit_applications', verbose_name='Client'
    )
    product = models.ForeignKey(
        CreditProduct, on_delete=models.PROTECT,
        related_name='applications', verbose_name='Produit'
    )
    amount_requested = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Montant demandé')
    duration_months = models.PositiveIntegerField(verbose_name='Durée (mois)')
    purpose = models.TextField(verbose_name='Objet du crédit')
    monthly_income = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Revenu mensuel')
    monthly_charges = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Charges mensuelles')
    employment_type = models.CharField(max_length=20, choices=EmploymentType.choices, default=EmploymentType.SALARIED, verbose_name='Statut professionnel')
    employment_years = models.DecimalField(max_digits=4, decimal_places=1, default=Decimal('0.0'), verbose_name='Années dans le poste')
    has_other_credits = models.BooleanField(default=False, verbose_name='Autres crédits en cours ?')
    other_credits_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Charge mensuelle autres crédits')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SUBMITTED, verbose_name='Statut')
    customer_notes = models.TextField(blank=True, verbose_name='Notes du client')
    rejection_reason = models.TextField(blank=True, verbose_name='Motif de rejet')
    submitted_at = models.DateTimeField(auto_now_add=True, verbose_name='Date de soumission')
    updated_at = models.DateTimeField(auto_now=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='decided_credits', verbose_name='Décidée par'
    )
    decided_at = models.DateTimeField(null=True, blank=True, verbose_name='Date de décision')

    class Meta:
        verbose_name = 'Demande de crédit'
        verbose_name_plural = 'Demandes de crédit'
        ordering = ['-submitted_at']
        indexes = [
            models.Index(fields=['reference']),
            models.Index(fields=['status']),
            models.Index(fields=['customer']),
        ]

    def __str__(self):
        return f"{self.reference} – {self.customer.full_name} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = f"CRD-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        super().save(*args, **kwargs)

    @property
    def disposable_income(self):
        return self.monthly_income - self.monthly_charges - self.other_credits_amount

    @property
    def debt_to_income_ratio(self):
        if not self.monthly_income or self.monthly_income == 0:
            return Decimal('0.00')
        total_debt = self.monthly_charges + self.other_credits_amount
        return (total_debt / self.monthly_income * Decimal('100')).quantize(Decimal('0.01'))

    def estimated_monthly_payment(self):
        r = self.product.base_interest_rate / Decimal('100') / Decimal('12')
        n = int(self.duration_months or 1)
        if r == 0:
            return (self.amount_requested / Decimal(n)).quantize(Decimal('0.01'))
        factor = (Decimal(1) + r) ** n
        monthly = self.amount_requested * r * factor / (factor - Decimal(1))
        return monthly.quantize(Decimal('0.01'))


class CreditAnalysis(models.Model):
    class RiskLevel(models.TextChoices):
        LOW = 'low', 'Faible'
        MEDIUM = 'medium', 'Modéré'
        HIGH = 'high', 'Élevé'
        CRITICAL = 'critical', 'Critique'

    class Recommendation(models.TextChoices):
        APPROVE = 'approve', 'Approuver'
        CONDITIONAL = 'conditional', 'Conditionnel'
        REJECT = 'reject', 'Rejeter'

    application = models.OneToOneField(
        CreditApplication, on_delete=models.CASCADE,
        related_name='analysis', verbose_name='Demande'
    )
    credit_score = models.PositiveIntegerField(default=0, verbose_name='Score (0–100)')
    dti_ratio = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'), verbose_name="Ratio d'endettement (%)")
    monthly_payment = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Mensualité estimée')
    total_interest = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Intérêts totaux')
    risk_level = models.CharField(max_length=20, choices=RiskLevel.choices, default=RiskLevel.MEDIUM, verbose_name='Niveau de risque')
    recommendation = models.CharField(max_length=20, choices=Recommendation.choices, default=Recommendation.CONDITIONAL, verbose_name='Recommandation')
    analyst_notes = models.TextField(blank=True, verbose_name="Notes de l'analyste")
    analyzed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
        related_name='credit_analyses', verbose_name='Analyste'
    )
    analyzed_at = models.DateTimeField(auto_now=True, verbose_name="Date d'analyse")

    class Meta:
        verbose_name = 'Analyse de crédit'
        verbose_name_plural = 'Analyses de crédit'

    def __str__(self):
        return f"Analyse {self.application.reference}"

    def compute(self):
        app = self.application
        self.dti_ratio = app.debt_to_income_ratio
        monthly = app.estimated_monthly_payment()
        self.monthly_payment = monthly
        self.total_interest = (monthly * Decimal(app.duration_months) - app.amount_requested).quantize(Decimal('0.01'))

        score = Decimal('100')
        if self.dti_ratio > Decimal('33'):
            score -= (self.dti_ratio - Decimal('33')) * Decimal('1.5')
        if app.has_other_credits:
            score -= Decimal('10')
        if app.employment_years < Decimal('1'):
            score -= Decimal('15')
        elif app.employment_years < Decimal('3'):
            score -= Decimal('5')
        # Income vs requested amount
        if app.monthly_income > 0:
            ratio = (monthly / app.monthly_income) * Decimal('100')
            if ratio > Decimal('40'):
                score -= (ratio - Decimal('40'))
        score_int = max(min(int(score), 100), 0)
        self.credit_score = score_int

        if score_int >= 80:
            self.risk_level = self.RiskLevel.LOW
            self.recommendation = self.Recommendation.APPROVE
        elif score_int >= 60:
            self.risk_level = self.RiskLevel.MEDIUM
            self.recommendation = self.Recommendation.CONDITIONAL
        elif score_int >= 40:
            self.risk_level = self.RiskLevel.HIGH
            self.recommendation = self.Recommendation.CONDITIONAL
        else:
            self.risk_level = self.RiskLevel.CRITICAL
            self.recommendation = self.Recommendation.REJECT


from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender='credits.CreditApplication')
def notify_credit_status(sender, instance, created, **kwargs):
    from core.utils import notify, notify_role
    customer_user = instance.customer.user if instance.customer else None

    if created:
        if customer_user:
            notify(customer_user, f"Votre demande de crédit {instance.reference} a été soumise.")
        notify_role('employee', f"Nouvelle demande de crédit {instance.reference} — {instance.customer.full_name}")
        return

    if not customer_user:
        return
    if instance.status == 'approved':
        notify(customer_user, f"Bonne nouvelle: votre crédit {instance.reference} a été approuvé.")
    elif instance.status == 'rejected':
        notify(customer_user, f"Votre demande de crédit {instance.reference} a été rejetée.")
    elif instance.status == 'disbursed':
        notify(customer_user, f"Le montant de votre crédit {instance.reference} a été débloqué.")
    elif instance.status == 'under_review':
        notify(customer_user, f"Votre demande de crédit {instance.reference} est en cours d'analyse.")


class RiskAssessment(models.Model):
    class Decision(models.TextChoices):
        APPROVE = 'approve', 'Approuver'
        REJECT = 'reject', 'Rejeter'
        ESCALATE = 'escalate', 'Escalader'

    application = models.OneToOneField(
        CreditApplication, on_delete=models.CASCADE,
        related_name='risk_assessment', verbose_name='Demande'
    )
    risk_score = models.PositiveIntegerField(default=0, verbose_name='Score de risque (0–100)')
    exposure_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'), verbose_name='Exposition (MAD)')
    mitigations = models.TextField(blank=True, verbose_name='Mesures de mitigation')
    decision = models.CharField(max_length=20, choices=Decision.choices, default=Decision.APPROVE, verbose_name='Décision')
    notes = models.TextField(blank=True, verbose_name='Notes')
    assessed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
        related_name='risk_assessments', verbose_name='Évaluateur'
    )
    assessed_at = models.DateTimeField(auto_now=True, verbose_name="Date d'évaluation")

    class Meta:
        verbose_name = 'Évaluation des risques'
        verbose_name_plural = 'Évaluations des risques'

    def __str__(self):
        return f"Risque {self.application.reference} – {self.get_decision_display()}"
