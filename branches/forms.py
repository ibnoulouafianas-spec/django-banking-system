from django import forms
from django.contrib.auth import get_user_model

from employees.models import Employee
from .models import Branch, BranchEmployee


class BranchForm(forms.ModelForm):
    class Meta:
        model = Branch
        fields = ('code', 'name', 'address', 'city', 'phone', 'email', 'manager', 'is_active', 'notes')
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'AG01'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'manager': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        User = get_user_model()
        self.fields['manager'].queryset = User.objects.filter(role__in=['admin', 'chef_agence']).order_by('username')
        self.fields['manager'].required = False


class AssignEmployeeForm(forms.ModelForm):
    class Meta:
        model = BranchEmployee
        fields = ('employee', 'role_at_branch')
        widgets = {
            'employee': forms.Select(attrs={'class': 'form-select'}),
            'role_at_branch': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['employee'].queryset = Employee.objects.filter(status='active').select_related('user')
