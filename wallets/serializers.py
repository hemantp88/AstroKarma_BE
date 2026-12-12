from decimal import Decimal
from rest_framework import serializers
from .models import RechargeIntent, WalletTransaction


class WalletSerializer(serializers.Serializer):
    balance = serializers.DecimalField(max_digits=12, decimal_places=2)
    currency = serializers.CharField()


class RechargeCreateSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    currency = serializers.CharField(min_length=3, max_length=3, default="INR")


class RechargeIntentSerializer(serializers.ModelSerializer):
    class Meta:
        model = RechargeIntent
        fields = ("id", "amount", "currency", "status", "created_at")
        read_only_fields = fields


class RechargeIntentListSerializer(serializers.ModelSerializer):
    class Meta:
        model = RechargeIntent
        fields = ("id", "amount", "currency", "status", "created_at")
        read_only_fields = fields


class WalletTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WalletTransaction
        fields = ("id", "kind", "amount", "balance_after", "currency", "description", "created_at")
        read_only_fields = fields
