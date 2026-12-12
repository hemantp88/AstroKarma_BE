from celery import shared_task
from .models import ConsultationSession
from .state_machine import SessionStatus
from .services import bill_due_minutes


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 5})
def bill_active_sessions(self):
    session_ids = ConsultationSession.objects.filter(status=SessionStatus.ACTIVE).values_list("id", flat=True)
    for session_id in session_ids.iterator(chunk_size=500):
        bill_due_minutes(session_id)
