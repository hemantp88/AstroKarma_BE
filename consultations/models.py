from django.conf import settings
from django.db import models
from django.db.models import Q
from core.models import AbstractDateTimeModel
from wallets.models import WalletTransaction
from .state_machine import SessionStatus


class ConsultationSession(AbstractDateTimeModel):
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="consultation_sessions")
    consultant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="consultant_sessions")
    status = models.CharField(max_length=24, choices=SessionStatus.choices, default=SessionStatus.ACTIVE, db_index=True)
    rate_per_minute = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="INR")
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)
    last_billed_through = models.PositiveIntegerField(default=0)
    end_reason = models.CharField(max_length=64, blank=True)
    idempotency_key = models.CharField(max_length=128)

    class Meta:
        indexes = [models.Index(fields=("status", "started_at"))]
        constraints = [
            models.UniqueConstraint(fields=("customer", "idempotency_key"), name="session_idempotency_unique"),
            models.UniqueConstraint(fields=("customer",), condition=Q(status="ACTIVE"), name="one_active_session_per_customer"),
            models.UniqueConstraint(fields=("consultant",), condition=Q(status="ACTIVE"), name="one_active_session_per_consultant"),
            models.CheckConstraint(check=Q(rate_per_minute__gt=0), name="session_rate_positive"),
            models.CheckConstraint(check=~Q(customer=models.F("consultant")), name="session_distinct_participants"),
        ]




class SessionMinuteCharge(AbstractDateTimeModel):
    session = models.ForeignKey(ConsultationSession, on_delete=models.PROTECT, related_name="minute_charges")
    minute_number = models.PositiveIntegerField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    charged_at = models.DateTimeField()
    wallet_transaction = models.OneToOneField(WalletTransaction, on_delete=models.PROTECT, related_name="minute_charge")

    class Meta:
        ordering = ("session_id", "minute_number")
        constraints = [
            models.UniqueConstraint(fields=("session", "minute_number"), name="session_minute_unique"),
            models.CheckConstraint(check=Q(minute_number__gt=0), name="minute_number_positive"),
        ]


class ConsultantProfile(AbstractDateTimeModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="consultant_profile")
    specialty = models.CharField(max_length=100, default="Astrology")
    rate_per_minute = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="INR")
    is_available = models.BooleanField(default=True, db_index=True)

    class Meta:
        constraints = [models.CheckConstraint(check=Q(rate_per_minute__gt=0), name="consultant_rate_positive")]
