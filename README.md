# User Payout Management System

Production-oriented FastAPI implementation for the SDE intern payout assignment. It pays a one-time 10% advance on pending sales, reconciles approved/rejected sales, enforces withdrawals, and safely recovers failed transfers.

## Run

```bash
docker compose up --build
```

The API is available at `http://localhost:8000`; interactive Swagger documentation is at `/docs`. Docker reads `.env.docker` and uses `postgres` as the database host. For local execution, copy/use `.env.local`, install `requirements.txt`, run `alembic upgrade head`, then `uvicorn app.main:app --reload`.

## API

| Area | Endpoints |
|---|---|
| Users | `POST /users`, `GET /users`, `GET /users/{id}` |
| Sales | `POST /sales`, `GET /sales`, `GET /sales/{id}`, `PATCH /sales/{id}/status` |
| Money | `GET /wallet/{user_id}`, `POST /advance-payout/run`, `POST /withdraw`, `GET /withdrawals/{user_id}`, `POST /recover/{withdrawal_id}` |

Create a user, then sales in `pending`. Run the advance job to issue 10% per eligible sale. Reconcile each sale to `approved` (remaining earnings) or `rejected` (recover advance without allowing a negative wallet).

## Design documentation

- [Architecture and diagrams](docs/architecture.md)
- [API reference](docs/api.md)
- [Database schema](docs/database-schema.md)
- [Design decisions and trade-offs](docs/design-decisions.md)
- [Initial Alembic migration](alembic/versions/0001_initial_schema.py)

## Financial invariants

- All money is `Decimal` / `NUMERIC(12,2)`.
- Every wallet movement has an immutable ledger record.
- Wallet rows are row-locked during balance and withdrawal changes.
- A sale's advance flag and ledger entry are committed atomically.
- Recovery is idempotent through `Withdrawal.recovered_at`.
