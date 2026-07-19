# API reference

FastAPI exposes the authoritative OpenAPI contract at `/openapi.json` and Swagger UI at `/docs`.

| Method | Path | Purpose |
|---|---|---|
| POST | `/users` | Create a user (`external_id`, `name`). |
| GET | `/users`, `/users/{id}` | List or retrieve users. |
| POST | `/sales` | Create a pending sale (`user_id`, `brand`, `earning`). |
| GET | `/sales`, `/sales/{id}` | List or retrieve sales. |
| PATCH | `/sales/{id}/status` | Reconcile to `approved` or `rejected`; this is one-way. |
| GET | `/wallet/{user_id}` | Return current withdrawable balance. |
| POST | `/advance-payout/run` | Manually execute the same job as the scheduler. |
| POST | `/withdraw` | Request a withdrawal (`user_id`, `amount`). |
| GET | `/withdrawals/{user_id}` | List withdrawal attempts. |
| POST | `/recover/{withdrawal_id}` | Idempotently restore a terminal failed withdrawal. |

Validation returns 422. Missing resources return 404. Financial rule conflicts (duplicate reconciliation, insufficient funds, or the 24-hour withdrawal limit) return 409.
