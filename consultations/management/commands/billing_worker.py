import time
from django.core.management.base import BaseCommand
from consultations.models import ConsultationSession
from consultations.services import bill_due_minutes
from consultations.state_machine import SessionStatus


class Command(BaseCommand):
    help = "Poll active sessions and apply due minute charges without Celery/Redis (local development)."

    def add_arguments(self, parser):
        parser.add_argument("--interval", type=float, default=2.0, help="Polling interval in seconds (default: 2).")

    def handle(self, *args, **options):
        interval = options["interval"]
        if interval <= 0:
            self.stderr.write("--interval must be greater than zero")
            return
        self.stdout.write(self.style.SUCCESS(f"Local billing worker started (poll interval {interval:g}s). Ctrl+C to stop."))
        try:
            while True:
                session_ids = ConsultationSession.objects.filter(status=SessionStatus.ACTIVE).values_list("id", flat=True)
                for session_id in session_ids.iterator(chunk_size=250):
                    try:
                        count = bill_due_minutes(session_id)
                        if count:
                            self.stdout.write(f"Session {session_id}: billed {count} minute(s).")
                    except Exception as error:
                        self.stderr.write(f"Session {session_id}: billing error: {error}")
                time.sleep(interval)
        except KeyboardInterrupt:
            self.stdout.write("\nLocal billing worker stopped.")
