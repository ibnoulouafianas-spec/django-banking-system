from django import forms
from decimal import Decimal
from .models import Transaction, TransactionFee, StandingOrder
from bank_accounts.models import BankAccount
from customers.models import Customer


class DepositForm(forms.Form):
    account = forms.ModelChoiceField(
        queryset=BankAccount.objects.filter(status='active'),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Compte destinataire'
    )
    amount = forms.DecimalField(
        max_digits=15, decimal_places=2, min_value=Decimal('0.01'),
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'}),
        label='Montant'
    )
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Description (facultatif)'}),
        label='Description'
    )

    def clean_amount(self):
        amount = self.cleaned_data['amount']
        if amount <= 0:
            raise forms.ValidationError('Le montant doit être positif.')
        return amount


class WithdrawalForm(forms.Form):
    account = forms.ModelChoiceField(
        queryset=BankAccount.objects.filter(status='active'),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Compte source'
    )
    amount = forms.DecimalField(
        max_digits=15, decimal_places=2, min_value=Decimal('0.01'),
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'}),
        label='Montant'
    )
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Description (facultatif)'}),
        label='Description'
    )


class TransferForm(forms.Form):
    source_account = forms.ModelChoiceField(
        queryset=BankAccount.objects.filter(status='active'),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Compte source'
    )
    destination_account = forms.ModelChoiceField(
        queryset=BankAccount.objects.filter(status='active'),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Compte destinataire'
    )
    amount = forms.DecimalField(
        max_digits=15, decimal_places=2, min_value=Decimal('0.01'),
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'}),
        label='Montant'
    )
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Description du virement'}),
        label='Description'
    )

    def clean(self):
        cleaned_data = super().clean()
        source = cleaned_data.get('source_account')
        dest = cleaned_data.get('destination_account')
        if source and dest and source == dest:
            raise forms.ValidationError('Impossible de virer vers le même compte.')
        return cleaned_data


class CustomerTransferForm(forms.Form):
    source_account = forms.ModelChoiceField(
        queryset=BankAccount.objects.none(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Compte source (votre compte)'
    )
    destination_account = forms.ModelChoiceField(
        queryset=BankAccount.objects.filter(status='active'),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Compte destinataire (autre client)'
    )
    amount = forms.DecimalField(
        max_digits=15, decimal_places=2, min_value=Decimal('0.01'),
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'}),
        label='Montant (MAD)'
    )
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Motif du virement'}),
        label='Description'
    )

    def __init__(self, *args, **kwargs):
        customer = kwargs.pop('customer', None)
        super().__init__(*args, **kwargs)
        if customer:
            self.fields['source_account'].queryset = BankAccount.objects.filter(customer=customer, status='active')
            self.fields['destination_account'].queryset = BankAccount.objects.filter(status='active').exclude(customer=customer)

    def clean(self):
        cleaned_data = super().clean()
        source = cleaned_data.get('source_account')
        dest = cleaned_data.get('destination_account')
        if source and dest and source == dest:
            raise forms.ValidationError('Vous ne pouvez pas effectuer un virement vers le même compte.')
        return cleaned_data


class TransactionSearchForm(forms.Form):
    query = forms.CharField(
        label='Recherche',
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control', 'placeholder': "Rechercher par identifiant, numéro de compte..."
        })
    )
    transaction_type = forms.ChoiceField(
        label="Type d'opération",
        choices=[('', 'Tous les types')] + Transaction.TransactionType.choices,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    status = forms.ChoiceField(
        label='Statut',
        choices=[('', 'Tous les statuts')] + Transaction.TransactionStatus.choices,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    date_from = forms.DateField(
        label='Date de début',
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    date_to = forms.DateField(
        label='Date de fin',
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )


class TransactionFilterForm(forms.Form):
    transaction_type = forms.ChoiceField(
        label="Type d'opération",
        choices=[('', 'Tous les types')] + Transaction.TransactionType.choices,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
    )
    status = forms.ChoiceField(
        label='Statut',
        choices=[('', 'Tous les statuts')] + Transaction.TransactionStatus.choices,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
    )
    date_from = forms.DateField(
        label='Date de début',
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control form-control-sm', 'type': 'date'})
    )
    date_to = forms.DateField(
        label='Date de fin',
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control form-control-sm', 'type': 'date'})
    )
