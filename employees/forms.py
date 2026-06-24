from django import forms
from .models import Employee


class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = (
            'position', 'department', 'salary', 'can_process_transactions',
            'can_open_accounts', 'can_manage_customers', 'can_view_reports',
            'max_transaction_limit', 'notes'
        )
        widgets = {
            'position': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.TextInput(attrs={'class': 'form-control'}),
            'salary': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'can_process_transactions': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'can_open_accounts': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'can_manage_customers': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'can_view_reports': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'max_transaction_limit': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
