from django.contrib import admin
from .models import RechargeIntent, Wallet, WalletTransaction


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ("user", "balance", "currency", "updated_at")
    search_fields = ("user__username", "user__email")
    readonly_fields = ("user", "balance", "currency", "created_at", "updated_at", "deleted_at")
    ordering = ("user__username",)

    def has_add_permission(self, request):
        return False


@admin.register(WalletTransaction)
class WalletTransactionAdmin(admin.ModelAdmin):
    list_display = ("wallet", "kind", "amount", "balance_after", "currency", "created_at")
    list_filter = ("kind", "currency", "created_at")
    search_fields = ("wallet__user__username", "provider_reference", "idempotency_key")
    readonly_fields = tuple(field.name for field in WalletTransaction._meta.fields)
    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(RechargeIntent)
class RechargeIntentAdmin(admin.ModelAdmin):
    list_display = ("wallet", "amount", "currency", "status", "provider_reference", "created_at")
    list_filter = ("status", "currency", "created_at")
    search_fields = ("wallet__user__username", "provider_reference", "idempotency_key")
    readonly_fields = tuple(field.name for field in RechargeIntent._meta.fields)

    def has_add_permission(self, request):
        return False
