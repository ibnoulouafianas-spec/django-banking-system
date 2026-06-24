from django import forms
from .models import CreditAnalysis, CreditApplication, CreditProduct, RiskAssessment


class CreditApplicationForm(forms.ModelForm):
    class Meta:
        model = CreditApplication
        fields = (
            'product', 'amount_requested', 'duration_months', 'purpose',
            'monthly_income', 'monthly_charges',
            'employment_type', 'employment_years',
            'has_other_credits', 'other_credits_amount',
            'customer_notes',
        )
        widgets = {
            'product': forms.Select(attrs={'class': 'form-select'}),
            'amount_requested': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'duration_months': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'purpose': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'monthly_income': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'monthly_charges': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'employment_type': forms.Select(attrs={'class': 'form-select'}),
            'employment_years': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
            'has_other_credits': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'other_credits_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'customer_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = CreditProduct.objects.filter(is_active=True)


class CreditAnalysisForm(forms.ModelForm):
    class Meta:
        model = CreditAnalysis
        fields = ('credit_score', 'risk_level', 'recommendation', 'analyst_notes')
        widgets = {
            'credit_score': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
            'risk_level': forms.Select(attrs={'class': 'form-select'}),
            'recommendation': forms.Select(attrs={'class': 'form-select'}),
            'analyst_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }


class RiskAssessmentForm(forms.ModelForm):
    class Meta:
        model = RiskAssessment
        fields = ('risk_score', 'exposure_amount', 'mitigations', 'decision', 'notes')
        widgets = {
            'risk_score': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
            'exposure_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'mitigations': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'decision': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
