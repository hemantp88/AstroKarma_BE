from rest_framework import serializers
from .models import ConsultationSession, ConsultantProfile


class SessionCreateSerializer(serializers.Serializer):
    consultant_id = serializers.IntegerField(min_value=1)


class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConsultationSession
        fields = ("id", "customer", "consultant", "status", "rate_per_minute", "currency",
                  "started_at", "ended_at", "last_billed_through", "end_reason", "created_at")
        read_only_fields = fields


class ConsultantProfileSerializer(serializers.ModelSerializer):
    consultant_id = serializers.IntegerField(source="user_id", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = ConsultantProfile
        fields = ("consultant_id", "username", "specialty", "rate_per_minute", "currency")
        read_only_fields = fields
