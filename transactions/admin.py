from django.contrib import admin
from .models import Transaction, TransactionApproval, TransactionFee, StandingOrder


class TransactionTypeFilter(admin.SimpleListFilter):
    title = "Type d'opération"
    parameter_name = 'txn_type'

    def lookups(self, request, model_admin):
        return Transaction.TransactionType.choices

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(transaction_type=self.value())
        return queryset


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        'transaction_id', 'transaction_type', 'amount', 'status',
        'source_account', 'destination_account', 'processed_by', 'created_at'
    )
    list_filter = (
        TransactionTypeFilter, 'status', 'created_at', 'transaction_type'
    )
    search_fields = (
        'transaction_id', 'source_account__account_number',
        'destination_account__account_number', 'description'
    )
    readonly_fields = (
        'transaction_id', 'balance_before', 'balance_after',
        'completed_at', 'created_at', 'updated_at'
    )
    date_hierarchy = 'created_at'
    list_select_related = ('source_account', 'destination_account', 'processed_by')

    fieldsets = (
        ("Informations de l'opération", {
            'fields': ('transaction_id', 'transaction_type', 'amount', 'status', 'reference')
        }),
        ('Comptes', {'fields': ('source_account', 'destination_account', 'customer')}),
        ('Détails financiers', {
            'fields': ('balance_before', 'balance_after', 'fee_amount', 'fee_accounted')
        }),
        ('Traitement', {
            'fields': ('processed_by', 'completed_at', 'ip_address', 'failure_reason')
        }),
        ('Description', {'fields': ('description',)}),
        ('Horodatages', {'fields': ('created_at', 'updated_at')}),
    )

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        if obj and obj.status == 'completed':
            return False
        return super().has_change_permission(request, obj)


@admin.register(TransactionFee)
class TransactionFeeAdmin(admin.ModelAdmin):
    list_display = ('transaction_type', 'percentage', 'fixed_amount', 'min_fee', 'max_fee', 'is_active')
    list_filter = ('transaction_type', 'is_active')


@admin.register(StandingOrder)
class StandingOrderAdmin(admin.ModelAdmin):
    list_display = ('customer', 'source_account', 'amount', 'frequency', 'next_execution', 'is_active')
    list_filter = ('frequency', 'is_active')
    date_hierarchy = 'next_execution'


@admin.register(TransactionApproval)
class TransactionApprovalAdmin(admin.ModelAdmin):
    list_display = ('transaction', 'status', 'requested_by', 'decided_by', 'created_at')
    list_filter = ('status', 'required_role')
    readonly_fields = ('created_at', 'decided_at')
