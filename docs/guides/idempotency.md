# Idempotency and uncertain outcomes

Authenticate and authorize before claiming a key or replaying a stored response. Bind the scope to the application, tenant, operation and authorization identity. Supply the SHA-256 hex digest of a canonical request representation. Canonicalization, response protection and reconciliation are application responsibilities.

## One process

`MWTech.Dotnet.Idempotency` 0.1.0 provides a bounded `InMemoryIdempotencyStore`. Share one store across callers in the same process. It does not survive restart or coordinate other processes. The [offline example](data-import-export.md) checks `Started`, `InProgress` and completed replay using synthetic data.

| State | Application action |
| --- | --- |
| `Started` | Only the returned ownership token can complete this claim. |
| `InProgress` | Return the application's pending response; do not repeat the operation. |
| `Completed` | Reauthorize and replay the bounded response snapshot. |
| `PayloadConflict` | Reject reuse of the key with different canonical content. |
| `Indeterminate` | Reconcile the original outcome; automatic replay is prohibited. |

Completed retention is explicit. Active and indeterminate claims never expire; capacity exhaustion needs application admission or reconciliation, not eviction of active work. Call `MarkIndeterminate` when execution failed or its external outcome is unknown. Never clear an unknown submission simply to retry it.

## Optional SQL Server persistence

`MWTech.Dotnet.Idempotency.EntityFrameworkCore` 0.1.0 supplies `EfCoreIdempotencyStore`. Use one caller-owned SQL Server `DbContext` per concurrent operation. Configure the model with `ConfigureIdempotency` and register the scoped store with `AddEfCoreIdempotency`. Neither operation applies a schema, starts cleanup or runs a database command. The [host setup](web-ef.md) compiles those registrations.

Generate, review and deploy an application-owned schema migration before using the store. Its hashed identity primary key is a native uniqueness constraint, rather than a check-then-insert convention. Keep the provider's mapped schema and cleanup index intact. MARS and implicit EF retry strategies are rejected. `BeginAsync` requires no pending tracked business changes so it cannot accidentally save them.

A claim returned inside a caller transaction is provisional until that transaction commits. For an operation confined to the same database, the caller can include claim, business changes and response completion in its own transaction. Confirm that commit before reporting completion. For external work, establish and confirm a durable claim before dispatch; do not hold an uncommitted claim while sending. Transaction disposal or a timeout does not prove an uncertain commit was absent.

`CompleteAsync` and `MarkIndeterminateAsync` conditionally update only the active owner and join an existing caller transaction. They do not save unrelated tracked changes. If commit or dispatch is uncertain, preserve the identity and reconcile through the application's recovery process. The provider supplies no retry worker, lease, external transaction or exactly-once guarantee.

`DeleteExpiredCompletedAsync` is explicit bounded cleanup. Deleting a completed record makes that key executable again, so retention and legal hold policy must approve that consequence. Active and indeterminate records are preserved. This documentation qualification compiled the SQL provider calls; it did not run SQL Server migrations, transactions or concurrency tests.