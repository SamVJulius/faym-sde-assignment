# Architecture and LLD

The API follows `router → service → repository → SQLAlchemy model`. Routers only translate HTTP. Services own all money rules and transaction boundaries; repositories contain database access.

```mermaid
flowchart LR
  Client --> Router --> Service --> Repository --> PostgreSQL
  Scheduler --> Service
  Service --> Gateway[Mock gateway]
```

## ER diagram

```mermaid
erDiagram
  USER ||--|| WALLET : owns
  USER ||--o{ SALE : earns
  USER ||--o{ WITHDRAWAL : requests
  USER ||--o{ PAYOUT_TRANSACTION : has
  SALE ||--o{ PAYOUT_TRANSACTION : explains
  WITHDRAWAL ||--o{ PAYOUT_TRANSACTION : explains
```

## Class diagram

```mermaid
classDiagram
  class PayoutService {
    +create_user()
    +run_advances()
    +reconcile()
    +withdraw()
    +recover()
  }
  class UserRepository
  class WalletRepository
  class SaleRepository
  class WithdrawalRepository
  class LedgerRepository
  PayoutService --> UserRepository
  PayoutService --> WalletRepository
  PayoutService --> SaleRepository
  PayoutService --> WithdrawalRepository
  PayoutService --> LedgerRepository
```

## Key sequences

```mermaid
sequenceDiagram
  participant J as Scheduler/API
  participant S as Payout service
  participant DB as PostgreSQL
  J->>S: run advances
  S->>DB: lock eligible sale (SKIP LOCKED)
  S->>DB: lock wallet, mark advance_paid
  S->>DB: credit wallet + immutable ledger entry
```

```mermaid
sequenceDiagram
  participant C as Client
  participant S as Payout service
  participant G as Mock gateway
  C->>S: withdraw
  S->>S: validate wallet, 24-hour limit, and funds
  S->>G: initiate transfer
  S->>S: persist debit and recover terminal failure once
```

`PayoutTransaction` is append-only by convention and represents every wallet movement. `Wallet.balance` is a fast running balance; the ledger provides auditability.
