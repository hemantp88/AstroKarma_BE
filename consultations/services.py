from datetime import timedelta
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import APIException, NotFound, ValidationError
from wallets.models import Wallet, WalletTransaction
from wallets.services import as_money, get_or_create_wallet
from .models import ConsultationSession, SessionMinuteCharge
from .state_machine import SessionStatus, transition_session


class Conflict(APIException):
    status_code = 409
    default_detail = "The session state conflicts with this request."
    default_code = "conflict"


def start_session(*, customer, consultant, rate_per_minute, idempotency_key, currency="INR"):
    rate_per_minute = as_money(rate_per_minute)
    if customer.pk == consultant.pk:
        raise ValidationError({"consultant": "Customer and consultant must be different users."})
    if rate_per_minute <= 0:
        raise ValidationError({"rate_per_minute": "Must be positive."})
    wallet = get_or_create_wallet(customer, currency)
    try:
        with transaction.atomic():
            existing = ConsultationSession.objects.filter(customer=customer, idempotency_key=idempotency_key).first()
            if existing:
                if existing.consultant_id != consultant.pk or existing.rate_per_minute != rate_per_minute:
                    raise ValidationError({"idempotency_key": "Already used with different session details."})
                return existing
            wallet = Wallet.objects.select_for_update().get(pk=wallet.pk)
            existing = ConsultationSession.objects.filter(customer=customer, idempotency_key=idempotency_key).first()
            if existing:
                if existing.consultant_id != consultant.pk or existing.rate_per_minute != rate_per_minute:
                    raise ValidationError({"idempotency_key": "Already used with different session details."})
                return existing
            active_participant = ConsultationSession.objects.filter(status=SessionStatus.ACTIVE).filter(
                Q(customer__in=(customer, consultant)) | Q(consultant__in=(customer, consultant))
            ).exists()
            if active_participant:
                raise Conflict("A customer or consultant already has an active session.")
            if wallet.currency != currency:
                raise ValidationError({"currency": "Currency does not match the wallet."})
            if wallet.balance < rate_per_minute:
                raise ValidationError({"balance": "Wallet must cover at least the first minute."})
            now = timezone.now()
            session = ConsultationSession.objects.create(
                customer=customer, consultant=consultant, rate_per_minute=rate_per_minute,
                currency=currency, started_at=now, idempotency_key=idempotency_key,
            )
            _charge_locked(session, wallet, 1, now)
            return session
    except IntegrityError as exc:
        if ConsultationSession.objects.filter(customer=customer, idempotency_key=idempotency_key).exists():
            existing = ConsultationSession.objects.get(customer=customer, idempotency_key=idempotency_key)
            if existing.consultant_id == consultant.pk and existing.rate_per_minute == rate_per_minute:
                return existing
        active_participant = ConsultationSession.objects.filter(status=SessionStatus.ACTIVE).filter(
            Q(customer__in=(customer, consultant)) | Q(consultant__in=(customer, consultant))
        ).exists()
        if active_participant:
            raise Conflict("A customer or consultant already has an active session.") from exc
        raise


def _charge_locked(session, wallet, minute_number, now):
    existing = SessionMinuteCharge.objects.filter(session=session, minute_number=minute_number).first()
    if existing:
        return existing
    if wallet.balance < session.rate_per_minute:
        update_fields = transition_session(
            session, SessionStatus.INSUFFICIENT_BALANCE, reason="insufficient_balance", at=now
        )
        session.save(update_fields=update_fields)
        return None
    wallet.balance -= session.rate_per_minute
    wallet.save(update_fields=("balance", "updated_at"))
    entry = WalletTransaction.objects.create(
        wallet=wallet, kind=WalletTransaction.Kind.SESSION_DEBIT,
        amount=-session.rate_per_minute, balance_after=wallet.balance,
        currency=wallet.currency, idempotency_key=f"session:{session.pk}:minute:{minute_number}",
        description=f"Consultation session {session.pk}, minute {minute_number}",
    )
    charge = SessionMinuteCharge.objects.create(
        session=session, minute_number=minute_number, amount=session.rate_per_minute,
        charged_at=now, wallet_transaction=entry,
    )
    session.last_billed_through = minute_number
    session.save(update_fields=("last_billed_through", "updated_at"))
    return charge


def bill_due_minutes(session_id, *, now=None, max_catch_up=5):
    """Charge minute 2+ at elapsed minute boundaries; first minute is charged on start."""
    now = now or timezone.now()
    charged = 0
    for _ in range(max_catch_up):
        with transaction.atomic():
            session = ConsultationSession.objects.select_for_update().filter(pk=session_id).first()
            if session is None or session.status != SessionStatus.ACTIVE:
                return charged
            next_minute = session.last_billed_through + 1
            due_at = session.started_at + timedelta(minutes=next_minute - 1)
            if now < due_at:
                return charged
            wallet = Wallet.objects.select_for_update().get(user_id=session.customer_id)
            result = _charge_locked(session, wallet, next_minute, now)
            if result is None:
                return charged
            charged += 1
    return charged


def finish_session(*, session_id, actor):
    with transaction.atomic():
        session = ConsultationSession.objects.select_for_update().filter(pk=session_id).first()
        if session is None:
            raise NotFound("Session not found.")
        if actor.pk not in (session.customer_id, session.consultant_id) and not actor.is_staff:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied()
        if session.status != SessionStatus.ACTIVE:
            return session
        update_fields = transition_session(
            session, SessionStatus.COMPLETED, reason="participant_finished", at=timezone.now()
        )
        session.save(update_fields=update_fields)
        return session
