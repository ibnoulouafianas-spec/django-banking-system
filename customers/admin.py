from django.contrib import admin
from .models import Customer


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'cin', 'email', 'phone', 'is_active', 'is_vip', 'registration_date', 'created_by')
    list_filter = ('is_active', 'is_vip', 'vip_tier', 'gender', 'nationality', 'registration_date')
    search_fields = ('full_name', 'cin', 'email', 'phone')
    readonly_fields = ('registration_date', 'created_by')
    date_hierarchy = 'registration_date'
    list_select_related = ('user', 'created_by')

    fieldsets = (
        ('Informations personnelles', {
            'fields': ('full_name', 'cin', 'date_of_birth', 'gender', 'nationality', 'profession')
        }),
        ('Coordonnées', {'fields': ('address', 'phone', 'email')}),
        ('Documents', {'fields': ('profile_picture', 'identity_document')}),
        ('Relation VIP', {'fields': ('is_vip', 'vip_tier', 'relationship_manager', 'vip_notes')}),
        ('Statut', {'fields': ('is_active', 'notes', 'registration_date', 'created_by')}),
    )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
