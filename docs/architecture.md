
# Architecture and state flow

## State diagram

```mermaid
stateDiagram-v2
    [*] --> ACTIVE: Start (wallet covers minute 1)
    ACTIVE --> COMPLETED: Customer or consultant finishes
    ACTIVE --> INSUFFICIENT_BALANCE: Next minute cannot be funded
    ACTIVE --> CANCELLED: Authorized cancellation
    COMPLETED --> [*]
    INSUFFICIENT_BALANCE --> [*]
    CANCELLED --> [*]
```

Only the active state is billable. Session state changes and charges are performed by domain services. Terminal states cannot be billed again.

## Entity relationships

```mermaid
erDiagram
    USER ||--o| WALLET : owns
    USER ||--o{ CONSULTATION_SESSION : customer
    USER ||--o{ CONSULTATION_SESSION : consultant
    USER ||--o| CONSULTANT_PROFILE : configures
    WALLET ||--o{ WALLET_TRANSACTION : records
    WALLET ||--o{ RECHARGE_INTENT : receives
    CONSULTATION_SESSION ||--o{ SESSION_MINUTE_CHARGE : incurs
    WALLET_TRANSACTION ||--o| SESSION_MINUTE_CHARGE : funds
```

## Billing transaction

```text
Celery scan -> lock session -> verify active and due -> lock wallet
           -> idempotency/unique minute check
           -> debit wallet + append ledger + create minute charge
           -> advance session billing cursor -> commit
```

All balance-affecting writes occur in one database transaction. A database unique constraint on `(session_id, minute_number)` is the final duplicate-charge guard. Recharge credits likewise require a verified provider event, an idempotent reference, and an atomic ledger-plus-balance update.

## Frontend integration

The customer frontend lives in the separate [AstroKarma_FE repository](https://github.com/hemantp88/AstroKarma_FE). It is a dependency-free HTML/CSS/JavaScript app. Its Python development server serves the static files and forwards `/api/*` requests to Django, which keeps local browser requests same-origin and avoids CORS setup.

```text
Browser -> frontend dev server (127.0.0.1:5173)
       -> /api/* proxy -> Django REST API (127.0.0.1:8000)
       -> JWT auth, wallet, consultant, and consultation endpoints
```

See [Frontend setup in the README](../README.md#frontend-setup) for cloning and running both repositories locally. The proxy target defaults to `http://127.0.0.1:8000` and can be changed with `BACKEND_URL` when starting `dev_server.py`.

## Important architecture decisions

| Problem | Solution |
|---|---|
| Duplicate recharge | Unique provider reference and idempotency key, processed with an atomic transaction. |
| Duplicate billing | Unique billed-minute record, `last_billed_through`, and a locked session row. |
| Negative wallet | Database check constraint on wallet balance plus atomic validation before debit. |
| Multiple active sessions | Partial unique constraints allow only one active session per customer and per consultant. |
| Invalid session transitions | Central transition rules allow only `ACTIVE` to a terminal state; terminal states cannot reopen. |
| Concurrent wallet updates | `select_for_update()` locks the wallet within each balance-changing transaction. |
| Money precision | `DecimalField(max_digits=12, decimal_places=2)` for wallet balances, rates, charges, and ledger values. |
| Financial audit | Append-only `WalletTransaction` ledger; admin edits/deletes are disabled for financial records. |
| Price changes | The session stores a rate snapshot at start, so consultant profile edits do not change active sessions. |
| Unauthorized access | JWT authentication and participant-scoped session queries; wallet/ledger endpoints derive the wallet from the authenticated user. |
