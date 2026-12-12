from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import RechargeIntent
from .serializers import (RechargeCreateSerializer, RechargeIntentListSerializer, RechargeIntentSerializer,
                          WalletSerializer, WalletTransactionSerializer)
from .services import confirm_recharge, create_recharge_intent, get_or_create_wallet


class WalletView(APIView):
    def get(self, request):
        wallet = get_or_create_wallet(request.user)
        return Response(WalletSerializer({"balance": wallet.balance, "currency": wallet.currency}).data)


class RechargeIntentView(APIView):
    """Lists the caller's intents and creates new pending intents."""
    def get(self, request):
        wallet = get_or_create_wallet(request.user)
        intents = RechargeIntent.objects.filter(wallet=wallet).order_by("-created_at")
        return Response({
            "results": RechargeIntentListSerializer(intents, many=True).data,
            "simulation_enabled": settings.DEBUG,
        })

    def post(self, request):
        serializer = RechargeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        key = request.headers.get("Idempotency-Key")
        if not key:
            raise ValidationError({"Idempotency-Key": "This header is required."})
        intent = create_recharge_intent(user=request.user, idempotency_key=key, **serializer.validated_data)
        return Response(RechargeIntentSerializer(intent).data, status=201)


class WalletTransactionListView(generics.ListAPIView):
    serializer_class = WalletTransactionSerializer

    def get_queryset(self):
        wallet = get_or_create_wallet(self.request.user)
        return wallet.transactions.all()


class SimulateRechargeConfirmationView(APIView):
    """Local demo payment only. Real deployments must use a signed provider webhook."""
    def post(self, request, intent_id):
        if not settings.DEBUG:
            raise PermissionDenied("Payment simulation is available only in DEBUG mode.")
        intent = get_object_or_404(RechargeIntent.objects.select_related("wallet"),
                                   pk=intent_id, wallet__user=request.user)
        entry = confirm_recharge(intent_id=intent.pk, provider_reference=f"local-demo-recharge-{intent.pk}")
        intent.refresh_from_db()
        wallet = intent.wallet
        wallet.refresh_from_db()
        return Response({
            "intent": RechargeIntentListSerializer(intent).data,
            "wallet": WalletSerializer({"balance": wallet.balance, "currency": wallet.currency}).data,
            "transaction_id": entry.pk,
        })
