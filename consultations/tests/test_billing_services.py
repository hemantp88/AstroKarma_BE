from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from consultations.models import ConsultationSession, SessionMinuteCharge
from consultations.state_machine import InvalidSessionTransition, SessionStatus, transition_session
from consultations.services import bill_due_minutes, finish_session, start_session
from wallets.models import WalletTransaction
from wallets.services import get_or_create_wallet


class SessionBillingTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.customer = user_model.objects.create_user(username="customer", password="test-password")
        self.consultant = user_model.objects.create_user(username="consultant", password="test-password")
        self.wallet = get_or_create_wallet(self.customer)
        self.wallet.balance = Decimal("25.00")
        self.wallet.save(update_fields=("balance", "updated_at"))
        self.rate = Decimal("10.00")

    def start(self):
        return start_session(customer=self.customer, consultant=self.consultant,
                             rate_per_minute=self.rate, idempotency_key="start-1")

    def test_start_charges_first_minute_and_snapshots_rate(self):
        session = self.start()
        self.wallet.refresh_from_db()
        self.assertEqual(session.status, SessionStatus.ACTIVE)
        self.assertEqual(session.last_billed_through, 1)
        self.assertEqual(self.wallet.balance, Decimal("15.00"))
        self.assertEqual(session.rate_per_minute, self.rate)

    def test_due_minute_is_charged_once(self):
        session = self.start()
        later = session.started_at + timedelta(minutes=1)
        self.assertEqual(bill_due_minutes(session.pk, now=later), 1)
        self.assertEqual(bill_due_minutes(session.pk, now=later), 0)
        self.wallet.refresh_from_db()
        self.assertEqual(self.wallet.balance, Decimal("5.00"))
        self.assertEqual(SessionMinuteCharge.objects.filter(session=session).count(), 2)
        self.assertEqual(WalletTransaction.objects.filter(kind=WalletTransaction.Kind.SESSION_DEBIT).count(), 2)

    def test_insufficient_balance_ends_session_without_negative_balance(self):
        session = self.start()
        bill_due_minutes(session.pk, now=session.started_at + timedelta(minutes=1))
        bill_due_minutes(session.pk, now=session.started_at + timedelta(minutes=2))
        session.refresh_from_db()
        self.wallet.refresh_from_db()
        self.assertEqual(session.status, SessionStatus.INSUFFICIENT_BALANCE)
        self.assertEqual(self.wallet.balance, Decimal("5.00"))
        self.assertEqual(session.last_billed_through, 2)

    def test_start_is_idempotent(self):
        first = self.start()
        second = self.start()
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(SessionMinuteCharge.objects.filter(session=first).count(), 1)

    def test_finish_is_idempotent_and_prevents_later_billing(self):
        session = self.start()
        finished = finish_session(session_id=session.pk, actor=self.customer)
        again = finish_session(session_id=session.pk, actor=self.customer)
        self.assertEqual(finished.pk, again.pk)
        self.assertEqual(bill_due_minutes(session.pk, now=timezone.now() + timedelta(minutes=10)), 0)

    def test_customer_cannot_open_two_active_sessions(self):
        from consultations.services import Conflict
        self.start()
        another_consultant = get_user_model().objects.create_user(username="consultant-2", password="test-password")
        with self.assertRaises(Conflict):
            start_session(customer=self.customer, consultant=another_consultant,
                          rate_per_minute=self.rate, idempotency_key="start-2")

    def test_consultant_cannot_accept_two_active_sessions(self):
        from consultations.services import Conflict
        self.start()
        another_customer = get_user_model().objects.create_user(username="customer-2", password="test-password")
        another_wallet = get_or_create_wallet(another_customer)
        another_wallet.balance = Decimal("20.00")
        another_wallet.save(update_fields=("balance", "updated_at"))
        with self.assertRaises(Conflict):
            start_session(customer=another_customer, consultant=self.consultant,
                          rate_per_minute=self.rate, idempotency_key="start-2")

    def test_terminal_session_rejects_invalid_transition(self):
        session = self.start()
        transition_session(session, SessionStatus.COMPLETED, reason="done", at=timezone.now())
        with self.assertRaises(InvalidSessionTransition):
            transition_session(session, SessionStatus.ACTIVE, reason="restart", at=timezone.now())
