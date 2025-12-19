from django.contrib import admin

# Register your models here.
# core/admin.py
from django.contrib import admin
from django.utils import timezone
from .models import User, Wallet, Transaction, KYC, FXRate, RiskFlag

# -----------------------------
# USER ADMIN
# -----------------------------
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('phone', 'email', 'country', 'kyc_level', 'is_active', 'created_at')
    list_filter = ('country', 'kyc_level', 'is_active')
    search_fields = ('phone', 'email')
    readonly_fields = ('created_at',)

# -----------------------------
# WALLET ADMIN
# -----------------------------
@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ('user', 'currency', 'balance', 'is_active', 'created_at')
    list_filter = ('currency', 'is_active')
    search_fields = ('user__phone',)

# -----------------------------
# TRANSACTION ADMIN
# -----------------------------
@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        'reference', 'transaction_type', 'status',
        'from_wallet', 'to_wallet', 'amount', 'currency', 'created_at'
    )
    list_filter = ('transaction_type', 'status', 'currency')
    search_fields = ('reference', 'from_wallet__user__phone', 'to_wallet__user__phone')
    readonly_fields = (
        'reference', 'from_wallet', 'to_wallet', 'amount', 'currency',
        'transaction_type', 'status', 'created_at'
    )

# -----------------------------
# KYC ADMIN
# -----------------------------
@admin.register(KYC)
class KYCAdmin(admin.ModelAdmin):
    list_display = ('user', 'document_type', 'status', 'submitted_at')
    list_filter = ('status', 'document_type')
    search_fields = ('user__phone', 'document_number')
    actions = ['approve_kyc', 'reject_kyc']

    def approve_kyc(self, request, queryset):
        queryset.update(status='APPROVED', reviewed_at=timezone.now())
        for kyc in queryset:
            kyc.user.kyc_level = 2
            kyc.user.save(update_fields=['kyc_level'])

    def reject_kyc(self, request, queryset):
        queryset.update(status='REJECTED', reviewed_at=timezone.now())

    approve_kyc.short_description = "Approve selected KYC"
    reject_kyc.short_description = "Reject selected KYC"

# -----------------------------
# FX RATE ADMIN
# -----------------------------
@admin.register(FXRate)
class FXRateAdmin(admin.ModelAdmin):
    list_display = ('base_currency', 'quote_currency', 'rate', 'spread', 'updated_at')
    list_filter = ('base_currency', 'quote_currency')
    search_fields = ('base_currency', 'quote_currency')

# -----------------------------
# RISK / FRAUD FLAG ADMIN
# -----------------------------
@admin.register(RiskFlag)
class RiskFlagAdmin(admin.ModelAdmin):
    list_display = ('user', 'reason', 'resolved', 'created_at')
    list_filter = ('resolved',)
    search_fields = ('user__phone', 'reason')
    actions = ['mark_as_resolved']