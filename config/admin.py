from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db.models import Sum
from consultations.models import ConsultationSession, ConsultantProfile
from consultations.state_machine import SessionStatus
from wallets.models import RechargeIntent, Wallet, WalletTransaction


class AstroKarmaAdminSite(admin.AdminSite):
    site_header = "AstroKarma Operations"
    site_title = "AstroKarma Admin"
    index_title = "Billing operations"
    index_template = "admin/dashboard_index.html"

    def index(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context["dashboard"] = {
            "users": get_user_model().objects.count(),
            "consultants": ConsultantProfile.objects.filter(is_available=True).count(),
            "wallets": Wallet.objects.count(),
            "wallet_totals": Wallet.objects.values("currency").annotate(total=Sum("balance")).order_by("currency"),
            "active_sessions": ConsultationSession.objects.filter(status=SessionStatus.ACTIVE).count(),
            "sessions": ConsultationSession.objects.count(),
            "pending_recharges": RechargeIntent.objects.filter(status=RechargeIntent.Status.PENDING).count(),
            "transactions": WalletTransaction.objects.count(),
        }
        return super().index(request, extra_context=extra_context)
