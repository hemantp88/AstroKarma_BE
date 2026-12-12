from django.db import models


class SessionStatus(models.TextChoices):
    ACTIVE = "ACTIVE", "Active"
    COMPLETED = "COMPLETED", "Completed"
    CANCELLED = "CANCELLED", "Cancelled"
    INSUFFICIENT_BALANCE = "INSUFFICIENT_BALANCE", "Insufficient balance"


TERMINAL_STATUSES = frozenset({
    SessionStatus.COMPLETED,
    SessionStatus.CANCELLED,
    SessionStatus.INSUFFICIENT_BALANCE,
})

ALLOWED_TRANSITIONS = {
    SessionStatus.ACTIVE: TERMINAL_STATUSES,
    SessionStatus.COMPLETED: frozenset(),
    SessionStatus.CANCELLED: frozenset(),
    SessionStatus.INSUFFICIENT_BALANCE: frozenset(),
}


class InvalidSessionTransition(ValueError):
    pass


def transition_session(session, next_status, *, reason, at):
    """Apply a valid lifecycle transition and return fields to persist."""
    allowed = ALLOWED_TRANSITIONS.get(session.status, frozenset())
    if next_status not in allowed:
        raise InvalidSessionTransition(f"Invalid session transition: {session.status} -> {next_status}")
    session.status = next_status
    session.ended_at = at
    session.end_reason = reason
    return ("status", "ended_at", "end_reason", "updated_at")
