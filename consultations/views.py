from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import ConsultationSession, ConsultantProfile
from .serializers import ConsultantProfileSerializer, SessionCreateSerializer, SessionSerializer
from .services import finish_session, start_session


class SessionListCreateView(generics.ListCreateAPIView):
    serializer_class = SessionSerializer

    def get_queryset(self):
        return ConsultationSession.objects.filter(customer=self.request.user) | ConsultationSession.objects.filter(consultant=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = SessionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        key = request.headers.get("Idempotency-Key")
        if not key:
            raise ValidationError({"Idempotency-Key": "This header is required."})
        profile = get_object_or_404(ConsultantProfile.objects.filter(is_available=True), user_id=serializer.validated_data["consultant_id"])
        session = start_session(customer=request.user, consultant=profile.user,
                                rate_per_minute=profile.rate_per_minute,
                                idempotency_key=key, currency=profile.currency)
        return Response(SessionSerializer(session).data, status=status.HTTP_201_CREATED)


class SessionDetailView(generics.RetrieveAPIView):
    serializer_class = SessionSerializer
    lookup_url_kwarg = "session_id"

    def get_queryset(self):
        return ConsultationSession.objects.filter(customer=self.request.user) | ConsultationSession.objects.filter(consultant=self.request.user)


class SessionFinishView(APIView):
    def post(self, request, session_id):
        session = finish_session(session_id=session_id, actor=request.user)
        return Response(SessionSerializer(session).data)


class ConsultantListView(generics.ListAPIView):
    """Authenticated customers can browse available consultant rates."""
    serializer_class = ConsultantProfileSerializer
    queryset = ConsultantProfile.objects.filter(is_available=True).select_related("user").order_by("user__username")
