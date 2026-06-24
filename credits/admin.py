from django.contrib import admin
from .models import CreditApplication, CreditAnalysis, CreditProduct, RiskAssessment


@admin.register(CreditProduct)
class CreditProductAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'min_amount', 'max_amount', 'base_interest_rate', 'is_active')
    list_filter = ('is_active', 'requires_collateral')
    search_fields = ('code', 'name')


@admin.register(CreditApplication)
class CreditApplicationAdmin(admin.ModelAdmin):
    list_display = ('reference', 'customer', 'product', 'amount_requested', 'duration_months', 'status', 'submitted_at')
    list_filter = ('status', 'product', 'employment_type')
    search_fields = ('reference', 'customer__full_name', 'customer__cin')
    readonly_fields = ('reference', 'submitted_at', 'updated_at', 'decided_at')
    date_hierarchy = 'submitted_at'


@admin.register(CreditAnalysis)
class CreditAnalysisAdmin(admin.ModelAdmin):
    list_display = ('application', 'credit_score', 'dti_ratio', 'risk_level', 'recommendation', 'analyzed_by', 'analyzed_at')
    list_filter = ('risk_level', 'recommendation')
    readonly_fields = ('analyzed_at',)


@admin.register(RiskAssessment)
class RiskAssessmentAdmin(admin.ModelAdmin):
    list_display = ('application', 'risk_score', 'exposure_amount', 'decision', 'assessed_by', 'assessed_at')
    list_filter = ('decision',)
    readonly_fields = ('assessed_at',)
