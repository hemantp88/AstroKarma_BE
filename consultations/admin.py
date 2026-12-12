from django.contrib import admin
from .models import ConsultationSession, ConsultantProfile, SessionMinuteCharge


@admin.register(ConsultationSession)
class ConsultationSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "consultant", "status", "rate_per_minute", "currency", "started_at", "ended_at")
    list_filter = ("status", "currency", "started_at")
    search_fields = ("customer__username", "consultant__username")
    readonly_fields = tuple(field.name for field in ConsultationSession._meta.fields)
    ordering = ("-started_at",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ConsultantProfile)
class ConsultantProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "specialty", "rate_per_minute", "currency", "is_available", "updated_at")
    list_filter = ("is_available", "currency")
    search_fields = ("user__username", "user__email")
    readonly_fields = ("created_at", "updated_at", "deleted_at")


@admin.register(SessionMinuteCharge)
class SessionMinuteChargeAdmin(admin.ModelAdmin):
    list_display = ("session", "minute_number", "amount", "charged_at", "wallet_transaction")
    search_fields = ("session__customer__username", "session__consultant__username")
    readonly_fields = tuple(field.name for field in SessionMinuteCharge._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
