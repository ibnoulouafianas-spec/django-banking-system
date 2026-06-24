from django import forms
from django.utils import timezone
from django.contrib.auth.forms import (
    AuthenticationForm, UserCreationForm, PasswordChangeForm
)
from django.contrib.auth import password_validation
from .models import User


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label='Identifiant ou adresse e-mail',
        widget=forms.TextInput(attrs={
            'class': 'form-control', 'placeholder': 'Identifiant ou adresse e-mail',
            'autofocus': True
        })
    )
    password = forms.CharField(
        label='Mot de passe',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control', 'placeholder': 'Mot de passe'
        })
    )
    remember_me = forms.BooleanField(required=False, initial=False, label='Se souvenir de moi')

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.locked_until and user.locked_until > timezone.now():
            raise forms.ValidationError(
                'Le compte est temporairement verrouillé. Veuillez réessayer plus tard.',
                code='locked'
            )


class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    phone = forms.CharField(max_length=20, required=False)

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'phone', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('Cette adresse e-mail est déjà utilisée.')
        return email


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone', 'profile_picture')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'profile_picture': forms.FileInput(attrs={'class': 'form-control'}),
        }


class CustomPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})


class EmployeeCreationForm(UserCreationForm):
    role = forms.ChoiceField(
        label='Rôle',
        choices=[('employee', 'Employé'), ('admin', 'Administrateur')],
        initial='employee'
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'phone', 'role', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})
