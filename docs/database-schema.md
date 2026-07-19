# Database schema

PostgreSQL is the system of record. All identifiers are UUIDs, all timestamps are timezone-aware UTC timestamps, and all monetary values use `NUMERIC(12,2)`. Application code uses Python `Decimal`, never floating-point arithmetic.

## Relationship overview

```mermaid
erDiagram
  USERS ||--|| WALLETS : owns
  USERS ||--o{ SALES : has
  USERS ||--o{ WITHDRAWALS : requests
  USERS ||--o{ PAYOUT_TRANSACTIONS : owns
  SALES ||--o{ PAYOUT_TRANSACTIONS : produces
  WITHDRAWALS ||--o{ PAYOUT_TRANSACTIONS : produces
```

## `users`

Affiliate users who earn from sales.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | Internal user identifier. |
| `external_id` | VARCHAR(100) | NOT NULL, UNIQUE, indexed | Stable identifier from the upstream/affiliate system, e.g. `john_doe`. |
| `name` | VARCHAR(200) | NOT NULL | Display name. |
| `created_at` | TIMESTAMPTZ | NOT NULL, default `now()` | Creation time. |

## `wallets`

One current-balance record per user. It is a denormalized balance cache whose changes are explained by the immutable payout ledger.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | Internal wallet identifier. |
| `user_id` | UUID | FK → `users.id`, NOT NULL, UNIQUE, indexed | Enforces exactly one wallet per user. Deletes with its user. |
| `balance` | NUMERIC(12,2) | NOT NULL, default `0.00` | Current withdrawable balance; service logic never allows it below zero. |
| `last_withdrawal_at` | TIMESTAMPTZ | nullable | Timestamp used to enforce one withdrawal every 24 hours. |
| `updated_at` | TIMESTAMPTZ | NOT NULL, default `now()` | Last balance-related update. |

Wallet reads that mutate money, reconcile sales, or withdraw funds acquire a PostgreSQL row lock (`SELECT … FOR UPDATE`).

## `sales`

Affiliate sales begin as `pending` and are reconciled exactly once to `approved` or `rejected`.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | Internal sale identifier. |
| `user_id` | UUID | FK → `users.id`, NOT NULL, indexed | User entitled to the sale earnings. |
| `brand` | VARCHAR(100) | NOT NULL | Brand associated with the sale. |
| `status` | VARCHAR(20) | NOT NULL, default `pending` | Lifecycle value: `pending`, `approved`, or `rejected`. |
| `earning` | NUMERIC(12,2) | NOT NULL | Gross sale earning before advance/final settlement. |
| `advance_paid` | BOOLEAN | NOT NULL, default `false` | Marks a successful one-time advance; prevents duplicate scheduler payouts. |
| `advance_amount` | NUMERIC(12,2) | NOT NULL, default `0.00` | Recorded 10% advance paid for this sale. |
| `pending_adjustment` | NUMERIC(12,2) | NOT NULL, default `0.00` | Portion of an advance from a rejected sale that could not yet be recovered. |
| `created_at` | TIMESTAMPTZ | NOT NULL, default `now()` | Sale creation time. |
| `reconciled_at` | TIMESTAMPTZ | nullable | Set during approved/rejected reconciliation. |

Indexes:

- `ix_sales_user_id` supports a user's sale lookup.
- `ix_sales_status_advance (status, advance_paid)` finds pending sales eligible for the advance scheduler.

## `withdrawals`

Each user-initiated transfer attempt. The gateway status is kept separately from the immutable debit/recovery ledger records.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | Internal withdrawal identifier. |
| `user_id` | UUID | FK → `users.id`, NOT NULL, indexed | User requesting the payout. |
| `amount` | NUMERIC(12,2) | NOT NULL | Amount debited from the wallet before gateway initiation. |
| `status` | VARCHAR(20) | NOT NULL, default `PENDING` | Mock-gateway outcome: `SUCCESS`, `FAILED`, `CANCELLED`, or `REJECTED`. |
| `gateway_reference` | VARCHAR(100) | UNIQUE, nullable | Idempotent external/mock gateway reference. |
| `recovered_at` | TIMESTAMPTZ | nullable | Set once the failed withdrawal has been credited back. |
| `created_at` | TIMESTAMPTZ | NOT NULL, default `now()` | Initiation timestamp. |

`recovered_at` makes recovery idempotent: a repeated recovery call cannot create a second credit.

## `payout_transactions`

Append-only financial ledger. This table is never updated or deleted by application workflows; each row is a signed movement that explains a wallet balance change.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | Ledger-entry identifier. |
| `user_id` | UUID | FK → `users.id`, NOT NULL, indexed | Wallet owner affected by the movement. |
| `sale_id` | UUID | FK → `sales.id`, nullable, indexed | Source sale when the movement concerns a sale. |
| `withdrawal_id` | UUID | FK → `withdrawals.id`, nullable, indexed | Source withdrawal when applicable. |
| `transaction_type` | VARCHAR(40) | NOT NULL | Semantic classification listed below. |
| `amount` | NUMERIC(12,2) | NOT NULL | Signed amount: positive credits the wallet; negative debits it. |
| `note` | TEXT | nullable | Optional explanation, such as deferred-adjustment recovery. |
| `created_at` | TIMESTAMPTZ | NOT NULL, default `now()` | Ledger-entry timestamp. |

| `transaction_type` | Amount sign | Created when |
|---|---:|---|
| `ADVANCE` | + | A pending sale receives its one-time 10% advance. |
| `FINAL_PAYOUT` | + | An approved sale credits its earnings less the advance already paid. |
| `REJECTED_ADJUSTMENT` | − | Available wallet balance is reclaimed after a sale is rejected. |
| `ADJUSTMENT_RECOVERY` | − | A pending rejected-sale adjustment is withheld from later earnings. |
| `WITHDRAWAL_DEBIT` | − | A withdrawal is initiated. |
| `WITHDRAWAL_RECOVERY` | + | A failed/cancelled/rejected withdrawal is returned to the wallet. |

## Database-level and service-level integrity

The initial migration establishes primary keys, foreign keys, uniqueness, defaults, and indexes. Financial rules that span multiple rows are enforced transactionally in the service layer:

1. The advance job locks eligible sales using `FOR UPDATE SKIP LOCKED`, checks `advance_paid`, updates the sale, credits its wallet, and writes the ledger entry in one transaction.
2. Reconciliation locks both the sale and wallet. A rejected sale deducts no more than the current balance; any remainder stays on that sale as `pending_adjustment`.
3. Future advances/final payouts first satisfy outstanding `pending_adjustment` values, then credit the remaining net amount to the wallet.
4. Withdrawal locks the wallet before checking the 24-hour limit and available funds, preventing concurrent withdrawals from bypassing either rule.
5. Failed-withdrawal recovery locks both withdrawal and wallet; a non-null `recovered_at` prevents double recovery.

The executable schema definition is versioned in [the initial Alembic migration](../alembic/versions/0001_initial_schema.py).
