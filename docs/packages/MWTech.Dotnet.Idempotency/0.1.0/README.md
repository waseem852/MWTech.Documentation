# MWTech.Dotnet.Idempotency

Version `0.1.0`, .NET 10. A bounded in-memory claim registry for one process. Owning-code MIT and supplied artwork are approved.  No database, HTTP middleware or MWTech foundation dependency is required.

![MWTech.Dotnet.Idempotency](https://raw.githubusercontent.com/waseem852/MWTech.Branding/c8ba1ddf915320e8f810fc12e1bb774130e1e38c/assets/nuget/MWTech.Dotnet.Idempotency/icon-512.png)

Authenticate and authorize before every claim/replay. Scope must bind tenant, authorized principal and operation. The caller supplies a SHA256 hex digest of a canonical request representation. A lock atomically returns `Started` with an opaque ownership token, `InProgress`, `Completed` with a copied response, `Indeterminate`, or `PayloadConflict`. Only the active owner may complete or mark indeterminate.

<!-- primary-example:start -->
```csharp
using System.Security.Cryptography;
using System.Text;
using MWTech.Dotnet.Idempotency;

var store = new InMemoryIdempotencyStore(TimeSpan.FromMinutes(10));
string digest = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes("canonical request")));
string scope = "authorized-tenant/authorized-user/create-report";
ClaimResult claim = store.Begin(scope, "caller-operation-key", digest);
if (claim.Status == ClaimStatus.Started)
{
    try
    {
        // Only synthetic, local work in this example.
        store.Complete(scope, "caller-operation-key", claim.OwnershipToken!.Value, "report-ready"u8);
    }
    catch
    {
        store.MarkIndeterminate(scope, "caller-operation-key", claim.OwnershipToken!.Value);
        throw;
    }
}
ClaimResult duplicate = store.Begin(scope, "caller-operation-key", digest);
Console.WriteLine(duplicate.Status);
```
<!-- primary-example:end -->

Completed responses expire after the configured retention window; a request arriving after expiry can become a new execution. This window is a material application policy. Active and indeterminate claims never expire or evict: unknown outcomes cannot automatically become retryable. A failed/unknown operation can exhaust capacity until the application reconciles it and manages registry lifetime; there is deliberately no reset/retry API.

Default capacity is 1,024 entries and maximum response snapshot is 64 KiB. Full capacity fails closed before granting a claim. Scope/key are bounded to 256 characters; response snapshots are copied at completion and replay. Do not retain secrets or sensitive response bytes without an application data/retention policy. The caller owns registry instance lifetime and must reuse the same instance for its process-wide scope.

Process restart, creating another registry, multiple servers or discarded registry state lose coordination. This package neither stores durable results nor joins a business transaction; it cannot protect external notifications/payments across crashes and never claims exactly-once effects. Prefer database uniqueness/native transactions or a mature inbox/outbox for durable business operations. Never infer that a missing external response means nothing executed.

Adoption of this core creates no database/schema migration. Keep old durable deduplication stores/IDs/results for their existing retention periods; do not replace them with this registry. Rollback/restart must not automatically replay uncertain external work. This provider is appropriate only when duplicate prevention within one living process is the complete required guarantee. The optional `MWTech.Dotnet.Idempotency.EntityFrameworkCore` package supports durable SQL Server claims with explicit caller-owned model/migrations and transactions. Switching providers requires deliberate application reconciliation of existing in-flight and indeterminate work; no automatic transfer or schema creation occurs.
