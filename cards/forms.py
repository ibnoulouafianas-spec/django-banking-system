from django import forms
from bank_accounts.models import BankAccount
from .models import BankCard, CardBlockRequest


class IssueCardForm(forms.ModelForm):
    class Meta:
        model = BankCard
        fields = ('account', 'holder_name', 'card_type', 'network',
                  'daily_withdrawal_limit', 'monthly_payment_limit')
        widgets = {
            'account': forms.Select(attrs={'class': 'form-select'}),
            'holder_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nom imprimé sur la carte'}),
            'card_type': forms.Select(attrs={'class': 'form-select'}),
            'network': forms.Select(attrs={'class': 'form-select'}),
            'daily_withdrawal_limit': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'monthly_payment_limit': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['account'].queryset = BankAccount.objects.filter(status='active').select_related('customer')


class BlockCardForm(forms.ModelForm):
    class Meta:
        model = CardBlockRequest
        fields = ('reason', 'description')
        widgets = {
            'reason': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3,
                                                  'placeholder': 'Précisez les circonstances (date, lieu, etc.)'}),
        }
