# Design decisions, trade-offs, and future work

- Money uses `Decimal` and PostgreSQL `NUMERIC(12,2)`, never float.
- The advance job locks candidate sales with `FOR UPDATE SKIP LOCKED`; the `advance_paid` flag is updated in the same transaction as the wallet and ledger. Concurrent workers therefore cannot double-pay a sale.
- Wallet and withdrawal workflows lock the wallet row. This serializes balance changes and the 24-hour check.
- A rejected sale deducts only the available balance. The remainder stays in `Sale.pending_adjustment`, then is automatically withheld from later approved/advance credits. This avoids a separate debt table while ensuring the wallet cannot go negative.
- The mock gateway returns a configured terminal status. Failed, cancelled, and rejected withdrawals are credited back automatically; `/recover/{id}` is idempotent and supports a later callback/manual recovery safely.
- The first version deliberately omits authentication, webhooks, retries/outbox delivery, pagination, and automated tests. A production evolution should add these plus a currency column, idempotency keys for public writes, ledger reconciliation, observability, and role-based admin reconciliation.
