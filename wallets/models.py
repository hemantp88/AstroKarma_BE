from django.conf import settings
from django.db import models
from django.db.models import Q
from core.models import AbstractDateTimeModel


class Wallet(AbstractDateTimeModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="wallet")
    currency = models.CharField(max_length=3, default="INR")
    balance = models.DecimalField(max_digits=12, decimal_places=2, default="0.00")

    class Meta:
        constraints = [models.CheckConstraint(check=Q(balance__gte=0), name="wallet_balance_nonnegative")]

    def __str__(self):
        return f"Wallet({self.user_id}, {self.balance} {self.currency})"


class WalletTransaction(AbstractDateTimeModel):
    class Kind(models.TextChoices):
        RECHARGE = "RECHARGE", "Recharge"
        SESSION_DEBIT = "SESSION_DEBIT", "Session debit"
        REFUND = "REFUND", "Refund"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment"

    wallet = models.ForeignKey(Wallet, on_delete=models.PROTECT, related_name="transactions")
    kind = models.CharField(max_length=24, choices=Kind.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2, help_text="Signed amount in currency units")
    balance_after = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3)
    idempotency_key = models.CharField(max_length=128, null=True, blank=True)
    provider_reference = models.CharField(max_length=128, null=True, blank=True)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ("-created_at", "-id")
        constraints = [
            models.UniqueConstraint(fields=("wallet", "idempotency_key"), condition=Q(idempotency_key__isnull=False), name="wallet_idempotency_unique"),
            models.UniqueConstraint(fields=("provider_reference",), condition=Q(provider_reference__isnull=False), name="provider_reference_unique"),
            models.CheckConstraint(check=~Q(amount=0), name="wallet_transaction_nonzero"),
        ]

    def soft_delete(self):
        raise ValueError("Financial ledger entries are immutable and cannot be soft-deleted")


class RechargeIntent(AbstractDateTimeModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        SUCCEEDED = "SUCCEEDED", "Succeeded"
        FAILED = "FAILED", "Failed"

    wallet = models.ForeignKey(Wallet, on_delete=models.PROTECT, related_name="recharge_intents")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    idempotency_key = models.CharField(max_length=128)
    provider_reference = models.CharField(max_length=128, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("wallet", "idempotency_key"), name="recharge_idempotency_unique"),
            models.UniqueConstraint(fields=("provider_reference",), condition=Q(provider_reference__isnull=False), name="recharge_provider_reference_unique"),
            models.CheckConstraint(check=Q(amount__gt=0), name="recharge_positive_amount"),
        ]
