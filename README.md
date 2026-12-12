# AstroKarma Wallet Billing API

A Django REST Framework starter implementation for prepaid, per-minute consultation billing. It uses precise decimal currency fields, an append-only wallet ledger, database transactions and row locks, idempotency keys, and a Celery worker for due-minute billing.

## Requirements

- Python 3.9+
- PostgreSQL for local development, production, and concurrency testing (omit `DATABASE_URL` only when using the SQLite fallback)
- Redis for Celery worker/beat processes

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set DATABASE_URL to your PostgreSQL database before migrating
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

This workspace is connected to the local PostgreSQL database `astrokarmabilling` at `127.0.0.1:5432` through its ignored `.env` file. Local `.env` values load automatically; do not commit secrets. For a fresh checkout, set `DATABASE_URL` to a database and role available on your machine.

Create Django users in the admin. Set up a `ConsultantProfile` for each consultant with a rate as a decimal currency amount and availability enabled. Wallets are created on first access. For a local demonstration, use the Django shell to create a wallet and seed funds only in a disposable development database; production credits must come from verified payment events.

## Run the API

- `POST /api/v1/token/` with `username` and `password` returns JWT access and refresh tokens. `POST /api/v1/token/refresh/` exchanges a refresh token for a new access token. Accounts are provisioned through Django admin or `createsuperuser`; public registration is not implemented.
- Send `Authorization: Bearer <access-token>` to API routes.
- `GET /api/v1/wallet/` returns the authenticated user's balance.
- `POST /api/v1/wallet/recharges/` with `Idempotency-Key` and `{ "amount": "100.00", "currency": "INR" }` creates a pending recharge intent. This endpoint does not credit funds.
- `GET /api/v1/wallet/transactions/` lists the authenticated user's ledger entries.
- `GET /api/v1/consultants/` lists available consultants and their rates.
- `POST /api/v1/sessions/` with `Idempotency-Key` and `{ "consultant_id": 2 }` starts a session at the consultant's server-configured rate and immediately charges minute 1.
- `GET /api/v1/sessions/` and `GET /api/v1/sessions/{id}/` return only sessions where the caller is a participant.
- `POST /api/v1/sessions/{id}/finish/` ends an active session idempotently.

All money fields use `DecimalField(max_digits=12, decimal_places=2)` and JSON decimal strings (for example, `"100.00"` INR). Client requests cannot set a wallet balance or session rate.

## Admin panel

Sign in at `/admin/` with a Django staff/superuser account. The admin index includes the billing dashboard, and all concrete application models plus Django users/groups are registered. Wallet balances, sessions, recharge intents, charges, and ledger rows are read-only in admin to protect financial history; consultant rates and availability can be managed there.

## Local end-to-end demo

Prepare three available demo consultants and a wallet for an existing customer (defaults to the first superuser):

```bash
python manage.py seed_demo_data --customer Hemant
```

The command is repeatable. Sign in to the frontend, open **Wallet activity**, and use **Simulate payment** on a pending recharge request. The simulation endpoint is enabled only when `DEBUG=true`; it does not contact or charge a real payment method. This wallet was already used to create a pending ₹100 INR request.

Start the local billing worker in a separate terminal:

```bash
python manage.py billing_worker --interval 2
```

Then choose an available astrologer and start a consultation in the frontend. The first minute is charged immediately; later minutes are charged at minute boundaries. End the session from its card. The worker uses the same transactional billing service as Celery and needs no Redis for this local demo. Press `Ctrl+C` to stop it.

## Frontend setup

The customer-facing frontend is maintained in a separate repository: [AstroKarma_FE](https://github.com/hemantp88/AstroKarma_FE). It is a dependency-free HTML, CSS, and JavaScript app served by a small Python development server; it does not need Node.js or `npm install`.

Clone it next to this backend repository:

```bash
git clone https://github.com/hemantp88/AstroKarma_FE.git ../AstroKarma-frontend
```

Start the backend first, following [Local setup](#local-setup), and leave it running at `http://127.0.0.1:8000`. In another terminal, start the frontend:

```bash
cd ../AstroKarma-frontend
python3 dev_server.py
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). The frontend development server serves the static app and proxies `/api/*` requests to Django, so local browser CORS configuration is not needed. To use a different backend address or frontend port, run:

```bash
BACKEND_URL=http://127.0.0.1:8001 PORT=5173 python3 dev_server.py
```

Create a customer account in Django admin or with `createsuperuser`. To try consultations, create an available `ConsultantProfile` and ensure the customer's wallet can cover the consultant's first minute. The frontend signs in through the JWT API and supports wallet activity, recharge intent creation, and consultation start/end. A recharge intent remains pending until a verified payment event is processed; the development-only simulation is available when `DEBUG=true`.

## Production billing worker

In production, run Redis, then start Celery:

```bash
celery -A config worker -l info
celery -A config beat -l info
```

Beat schedules a scan every 10 seconds. The worker charges due minute numbers in order, with a maximum of five overdue minutes per scan call. The first unfunded minute ends the session without driving the wallet negative. Configure monitoring and task alerting before production use.

## Payment integration boundary

`create_recharge_intent` only creates a pending intent. `wallets.services.confirm_recharge` is deliberately an internal service that must be called only after a provider adapter verifies the webhook signature, event identity, amount, currency, and successful status. A payment provider has not been selected, so no provider-specific signature code is included yet. The frontend exposes a local-only simulated confirmation while `DEBUG=true`; it is denied when `DEBUG=false`. Never expose `confirm_recharge` directly in production.

## Tests

The service-level cases are in `wallets/tests/` and `consultations/tests/`. Run them with:

```bash
python manage.py test
```

Use PostgreSQL to validate production transaction and row-lock behavior; SQLite does not provide equivalent `select_for_update()` semantics.

## Architecture and state flow

See [docs/architecture.md](docs/architecture.md). The shared base model is `core.models.AbstractDateTimeModel` and is inherited by each project model. It supplies `created_at`, `updated_at`, `deleted_at`, an active manager, and an unfiltered manager. Financial ledger records reject soft deletion.

## Current scope and follow-up

This is the initial backend foundation. Before deployment, add a provider-specific webhook adapter, consultant authorization/onboarding, rate-change administration, API throttling, structured audit logging, production secrets management, database migrations committed to version control, and reconciliation/monitoring. Confirm the assignment's final rounding, grace-period, refund, and outage catch-up policy before treating billing behavior as final.
