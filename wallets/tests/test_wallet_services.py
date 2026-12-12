from django.contrib.auth import get_user_model
from decimal import Decimal
from django.test import TestCase
from rest_framework.exceptions import ValidationError
from wallets.models import RechargeIntent, WalletTransaction
from wallets.services import confirm_recharge, create_recharge_intent, get_or_create_wallet


class WalletServiceTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="customer", password="test-password")
        self.wallet = get_or_create_wallet(self.user)

    def test_recharge_is_credited_once_after_confirmation(self):
        intent = create_recharge_intent(user=self.user, amount=Decimal("100.00"), idempotency_key="recharge-1")
        self.assertEqual(intent.status, RechargeIntent.Status.PENDING)
        entry = confirm_recharge(intent_id=intent.pk, provider_reference="provider-1")
        self.wallet.refresh_from_db()
        self.assertEqual(self.wallet.balance, Decimal("100.00"))
        self.assertEqual(entry.kind, WalletTransaction.Kind.RECHARGE)
        confirm_recharge(intent_id=intent.pk, provider_reference="provider-1")
        self.wallet.refresh_from_db()
        self.assertEqual(self.wallet.balance, Decimal("100.00"))

    def test_recharge_idempotency_rejects_changed_amount(self):
        create_recharge_intent(user=self.user, amount=Decimal("100.00"), idempotency_key="same-key")
        with self.assertRaises(ValidationError):
            create_recharge_intent(user=self.user, amount=Decimal("120.00"), idempotency_key="same-key")

    def test_nonpositive_recharge_is_rejected(self):
        with self.assertRaises(ValidationError):
            create_recharge_intent(user=self.user, amount=Decimal("0.00"), idempotency_key="zero")
