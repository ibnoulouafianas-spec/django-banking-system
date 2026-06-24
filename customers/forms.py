from django import forms
from .models import Customer, Demand


class CustomerForm(forms.ModelForm):
    PROFESSION_CHOICES = [
        ('', '---------'),
        ('student', 'Étudiant'),
        ('engineer', 'Ingénieur'),
        ('doctor', 'Médecin'),
        ('teacher', 'Enseignant'),
        ('lawyer', 'Avocat'),
        ('businessman', "Homme d'affaires"),
        ('freelancer', 'Indépendant'),
        ('retired', 'Retraité'),
        ('other', 'Autre'),
    ]

    profession = forms.ChoiceField(
        label='Profession',
        choices=PROFESSION_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_profession'})
    )
    custom_profession = forms.CharField(
        label='Préciser la profession',
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control mt-2', 'placeholder': 'Veuillez préciser...', 'id': 'id_custom_profession'})
    )

    class Meta:
        model = Customer
        fields = (
            'full_name', 'cin', 'date_of_birth', 'gender', 'address',
            'phone', 'email', 'profession', 'nationality',
            'profile_picture', 'identity_document', 'notes'
        )
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nom complet'}),
            'cin': forms.TextInput(attrs={'class': 'form-control', 'placeholder': "CIN / Carte d'identité nationale"}),
            'date_of_birth': forms.DateInput(attrs={
                'class': 'form-control', 'type': 'date'
            }),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'address': forms.Textarea(attrs={
                'class': 'form-control', 'rows': 3, 'placeholder': 'Adresse complète'
            }),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+212 6XX XX XX XX'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@exemple.com'}),
            'nationality': forms.TextInput(attrs={'class': 'form-control'}),
            'profile_picture': forms.FileInput(attrs={'class': 'form-control'}),
            'identity_document': forms.FileInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Notes internes...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.profession:
            if not any(self.instance.profession == choice[0] for choice in self.PROFESSION_CHOICES):
                self.initial['profession'] = 'other'
                self.initial['custom_profession'] = self.instance.profession

    def clean(self):
        cleaned_data = super().clean()
        profession = cleaned_data.get('profession')
        custom_profession = cleaned_data.get('custom_profession')

        if profession == 'other':
            if not custom_profession:
                self.add_error('custom_profession', 'Veuillez préciser votre profession.')
            else:
                cleaned_data['profession'] = custom_profession
        return cleaned_data

    def clean_cin(self):
        cin = self.cleaned_data['cin'].upper().strip()
        qs = Customer.objects.filter(cin=cin)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('Un client avec ce CIN existe déjà.')
        return cin

    def clean_phone(self):
        phone = self.cleaned_data['phone'].strip()
        return phone

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        qs = Customer.objects.filter(email=email)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('Un client avec cette adresse e-mail existe déjà.')
        return email


class CustomerSearchForm(forms.Form):
    query = forms.CharField(
        label='Recherche',
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control', 'placeholder': 'Rechercher par nom, CIN, e-mail ou téléphone...'
        })
    )


class DemandForm(forms.ModelForm):
    class Meta:
        model = Demand
        fields = ('demand_type', 'title', 'description')
        widgets = {
            'demand_type': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Demande de carnet de chèques'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Décrivez votre demande en détail...'}),
        }
