from decimal import Decimal
from django.db import transaction
from rest_framework.exceptions import ValidationError
from .models import RechargeIntent, Wallet, WalletTransaction

CENT = Decimal("0.01")


def as_money(value):
    amount = Decimal(str(value)).quantize(CENT)
    if amount != Decimal(str(value)):
        raise ValidationError({"amount": "Amounts must have at most two decimal places."})
    return amount


def get_or_create_wallet(user, currency="INR"):
    wallet, _ = Wallet.objects.get_or_create(user=user, defaults={"currency": currency})
    return wallet


def create_recharge_intent(*, user, amount, idempotency_key, currency="INR"):
    amount = as_money(amount)
    if amount <= 0:
        raise ValidationError({"amount": "Must be a positive amount."})
    wallet = get_or_create_wallet(user, currency)
    intent, created = RechargeIntent.objects.get_or_create(
        wallet=wallet, idempotency_key=idempotency_key,
        defaults={"amount": amount, "currency": currency},
    )
    if not created and (intent.amount != amount or intent.currency != currency):
        raise ValidationError({"idempotency_key": "Already used with different recharge details."})
    return intent


def confirm_recharge(*, intent_id, provider_reference):
    """Call only after the payment adapter has verified provider signature and status."""
    with transaction.atomic():
        intent = RechargeIntent.objects.select_for_update().select_related("wallet").get(pk=intent_id)
        wallet = Wallet.objects.select_for_update().get(pk=intent.wallet_id)
        if intent.status == RechargeIntent.Status.SUCCEEDED:
            if intent.provider_reference != provider_reference:
                raise ValidationError({"provider_reference": "Recharge was already confirmed with another provider reference."})
            return WalletTransaction.objects.get(wallet=wallet, idempotency_key=f"recharge:{intent.pk}")
        if intent.status != RechargeIntent.Status.PENDING:
            raise ValidationError({"status": "Only pending recharges can be confirmed."})
        if intent.currency != wallet.currency:
            raise ValidationError({"currency": "Recharge currency does not match wallet currency."})
        wallet.balance += intent.amount
        wallet.save(update_fields=("balance", "updated_at"))
        entry = WalletTransaction.objects.create(
            wallet=wallet, kind=WalletTransaction.Kind.RECHARGE, amount=intent.amount,
            balance_after=wallet.balance, currency=wallet.currency,
            provider_reference=provider_reference, idempotency_key=f"recharge:{intent.pk}",
            description="Verified wallet recharge",
        )
        intent.status = RechargeIntent.Status.SUCCEEDED
        intent.provider_reference = provider_reference
        intent.save(update_fields=("status", "provider_reference", "updated_at"))
        return entry


def apply_adjustment(*, wallet_id, amount, description):
    """Explicit audited adjustment helper; callers must enforce staff authorization."""
    amount = as_money(amount)
    if amount == 0:
        raise ValidationError({"amount": "Must not be zero."})
    with transaction.atomic():
        wallet = Wallet.objects.select_for_update().get(pk=wallet_id)
        new_balance = wallet.balance + amount
        if new_balance < 0:
            raise ValidationError({"balance": "Adjustment would make the wallet negative."})
        wallet.balance = new_balance
        wallet.save(update_fields=("balance", "updated_at"))
        return WalletTransaction.objects.create(
            wallet=wallet, kind=WalletTransaction.Kind.ADJUSTMENT, amount=amount,
            balance_after=new_balance, currency=wallet.currency, description=description[:255],
        )
