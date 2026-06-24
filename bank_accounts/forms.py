from django import forms
from decimal import Decimal
from .models import BankAccount, AccountType
from customers.models import Customer


class AccountTypeForm(forms.ModelForm):
    class Meta:
        model = AccountType
        fields = ('name', 'code', 'description', 'minimum_balance', 'interest_rate', 'overdraft_limit', 'is_active')
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'minimum_balance': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'interest_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'overdraft_limit': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class BankAccountForm(forms.ModelForm):
    class Meta:
        model = BankAccount
        fields = ('customer', 'account_type', 'currency', 'overdraft_limit', 'notes')

    customer = forms.ModelChoiceField(
        queryset=Customer.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'customer-select'}),
        label='Client'
    )
    account_type = forms.ModelChoiceField(
        queryset=AccountType.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Type de compte'
    )
    currency = forms.ChoiceField(
        choices=BankAccount.Currency.choices,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Devise'
    )
    initial_deposit = forms.DecimalField(
        max_digits=15, decimal_places=2, initial=Decimal('0.00'),
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        label='Dépôt initial'
    )
    overdraft_limit = forms.DecimalField(
        max_digits=15, decimal_places=2, required=False, initial=Decimal('0.00'),
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        label='Découvert autorisé'
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        label='Notes'
    )

    def clean_initial_deposit(self):
        amount = self.cleaned_data['initial_deposit']
        if amount < Decimal('0.00'):
            raise forms.ValidationError('Le dépôt initial ne peut pas être négatif.')
        account_type = self.cleaned_data.get('account_type')
        if account_type and amount < account_type.minimum_balance:
            raise forms.ValidationError(
                f"Le dépôt initial doit être d'au moins {account_type.minimum_balance} "
                f'pour les comptes {account_type.name}.'
            )
        return amount


class BankAccountSearchForm(forms.Form):
    query = forms.CharField(
        label='Recherche',
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control', 'placeholder': 'Rechercher par numéro de compte, IBAN ou nom du client...'
        })
    )
    status = forms.ChoiceField(
        label='Statut',
        choices=[('', 'Tous les statuts')] + BankAccount.AccountStatus.choices,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    account_type = forms.ModelChoiceField(
        label='Type de compte',
        queryset=AccountType.objects.all(), required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label='Tous les types de compte'
    )
