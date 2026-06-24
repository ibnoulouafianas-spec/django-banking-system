from django.contrib import admin
from .models import AccountType, BankAccount


@admin.register(AccountType)
class AccountTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'minimum_balance', 'interest_rate', 'overdraft_limit', 'is_active')
    search_fields = ('name', 'code')


@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = ('account_number', 'customer', 'account_type', 'balance', 'currency', 'status', 'opening_date')
    list_filter = ('status', 'currency', 'account_type', 'opening_date')
    search_fields = ('account_number', 'iban', 'customer__full_name', 'customer__cin')
    readonly_fields = ('account_number', 'iban', 'opening_date')
    date_hierarchy = 'opening_date'
    list_select_related = ('customer', 'account_type', 'opened_by')

    fieldsets = (
        ('Informations du compte', {
            'fields': ('account_number', 'iban', 'account_type', 'currency', 'customer', 'secondary_holders')
        }),
        ('Données financières', {'fields': ('balance', 'overdraft_limit', 'monthly_fee')}),
        ('Statut', {'fields': ('status', 'opening_date', 'closing_date', 'suspended_date', 'last_transaction_date')}),
        ('Informations complémentaires', {'fields': ('is_joint_account', 'notes', 'opened_by')}),
    )
