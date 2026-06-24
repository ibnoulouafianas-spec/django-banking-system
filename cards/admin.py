from django.contrib import admin
from .models import BankCard, CardBlockRequest


@admin.register(BankCard)
class BankCardAdmin(admin.ModelAdmin):
    list_display = ('masked_number', 'holder_name', 'card_type', 'network', 'status', 'expiry_date', 'issued_at')
    list_filter = ('status', 'card_type', 'network')
    search_fields = ('card_number', 'holder_name', 'account__account_number')
    readonly_fields = ('card_number', 'cvv', 'issued_at', 'activated_at', 'blocked_at')


@admin.register(CardBlockRequest)
class CardBlockRequestAdmin(admin.ModelAdmin):
    list_display = ('card', 'reason', 'status', 'requested_by', 'created_at')
    list_filter = ('status', 'reason')
    readonly_fields = ('created_at', 'processed_at')
