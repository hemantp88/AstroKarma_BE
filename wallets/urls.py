from django.urls import path
from .views import (RechargeIntentView, SimulateRechargeConfirmationView,
                    WalletTransactionListView, WalletView)

urlpatterns = [
    path("", WalletView.as_view(), name="wallet"),
    path("recharges/", RechargeIntentView.as_view(), name="recharge-intent"),
    path("recharges/<int:intent_id>/simulate-confirm/", SimulateRechargeConfirmationView.as_view(), name="simulate-recharge-confirmation"),
    path("transactions/", WalletTransactionListView.as_view(), name="wallet-transactions"),
]
