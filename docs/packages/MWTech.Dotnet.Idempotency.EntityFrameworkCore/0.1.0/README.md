# MWTech.Dotnet.Idempotency.EntityFrameworkCore

![MWTech EF Core Idempotency](https://raw.githubusercontent.com/waseem852/MWTech.Branding/c8ba1ddf915320e8f810fc12e1bb774130e1e38c/assets/nuget/MWTech.Dotnet.Idempotency.EntityFrameworkCore/icon-512.png)

An optional .NET 10 SQL Server provider for durable duplicate-request prevention. It reuses the core `ClaimStatus` and `ClaimResult` types without changing `InMemoryIdempotencyStore`. The core remains usable without EF Core. Version: **0.1.0**.

The caller owns authentication, the DbContext, transactions, migrations, request canonicalization, encryption and reconciliation. No migration or cleanup runs during registration. SQL Server is the supported relational provider; SQLite and other providers are not claimed. MARS and implicit EF execution retries are rejected to preserve savepoint and explicit transaction/retry ownership.

## Atomic database business work

Install `MWTech.Dotnet.Idempotency.EntityFrameworkCore` 0.1.0, configure the optional model and apply an independently reviewed caller migration before running this example. The example joins the claim, business write and completed response in one caller-owned SQL transaction. Authenticate and authorize the operation and any replay before reaching this code.

```csharp
using System.Security.Cryptography;
using System.Text;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using MWTech.Dotnet.Idempotency;
using MWTech.Dotnet.Idempotency.EntityFrameworkCore;

string connectionString = Environment.GetEnvironmentVariable("MWTECH_IDEMPOTENCY_SQL")
    ?? throw new InvalidOperationException("Configure the caller-owned SQL connection.");
var services = new ServiceCollection();
services.AddDbContext<OrderContext>(options => options.UseSqlServer(connectionString));
services.AddEfCoreIdempotency<OrderContext>(TimeSpan.FromDays(1), maxResponseBytes: 65536);
using var provider = services.BuildServiceProvider();
await using var scope = provider.CreateAsyncScope();
var context = scope.ServiceProvider.GetRequiredService<OrderContext>();
var store = scope.ServiceProvider.GetRequiredService<EfCoreIdempotencyStore>();

// This canonical representation and authenticated application/tenant/operation scope are caller-owned.
string fingerprint = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes("order:v1:quantity=1")));
const string operationScope = "application/tenant/orders/create/v1";
const string requestKey = "example-request-001";
await using var transaction = await context.Database.BeginTransactionAsync();
ClaimResult claim = await store.BeginAsync(operationScope, requestKey, fingerprint);
if (claim.Status == ClaimStatus.Started)
{
    context.Orders.Add(new Order { Id = Guid.NewGuid(), Quantity = 1 });
    await context.SaveChangesAsync();
    await store.CompleteAsync(operationScope, requestKey, claim.OwnershipToken!.Value,
        Encoding.UTF8.GetBytes("{\"accepted\":true}"));
    await transaction.CommitAsync();
    Console.WriteLine("Committed business state and idempotency completion.");
}
else
{
    await transaction.RollbackAsync();
    if (claim.Status == ClaimStatus.Completed)
    {
        byte[] responseForAuthorizedCaller = claim.Response!;
        Console.WriteLine($"Replay available: {responseForAuthorizedCaller.Length} bytes.");
    }
    else
    {
        Console.WriteLine($"No execution granted: {claim.Status}.");
    }
}

sealed class OrderContext(DbContextOptions<OrderContext> options) : DbContext(options)
{
    public DbSet<Order> Orders => Set<Order>();
    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.ConfigureIdempotency();
        modelBuilder.Entity<Order>().HasKey(order => order.Id);
    }
}

sealed class Order
{
    public Guid Id { get; set; }
    public int Quantity { get; set; }
}
```

`BeginAsync` requires a context without pending tracked changes so it cannot unexpectedly save business entities. It adds, saves and detaches only its claim candidate. `CompleteAsync` and `MarkIndeterminateAsync` use conditional database updates and never flush unrelated tracked entities. They join any existing caller transaction; their successful return does not confirm that transaction committed. Use independent DbContexts for concurrent callers, and do not keep tracked `IdempotencyRecord` instances alongside direct updates.

## External side effects

For an external operation, first obtain `Started` **and confirm the claim's transaction committed durably**. A `Started` result inside an uncommitted caller transaction grants only provisional ownership for database work in that transaction. Do not send a notification, charge a payment or perform another external effect before durable claim commitment.

After confirmed external work, complete in a separate short database operation. An unknown external outcome may be marked `Indeterminate` by its active owner; it must never be cleared just to retry. If a save or commit fails, is cancelled or loses its acknowledgement, the claim may already exist or completion may already be durable. Reconcile using a fresh context and the same key/fingerprint; never infer absence from the exception. A recovered `InProgress`/`Indeterminate` claim grants no execution token. If atomic coordination with external work is impossible, the application needs its own recovery protocol. This package does **not** provide exactly-once external effects, fencing, leases, distributed failure recovery or automated replay.

## Identity, response and retention policy

- Scope binds application, authenticated tenant/principal where necessary, operation and operation version. Keys are local to that scope. Both are case-sensitive exact strings of at most 256 UTF16 characters, without controls or malformed Unicode.
- The native primary key is uppercase SHA256 of big-endian UTF8 byte lengths followed by scope/key bytes. This preserves case, trailing spaces and framing distinctions across SQL collation. Stored scope/key are compared ordinal before replay, so a hash/identity mismatch fails closed.
- Supply a 64-character SHA256 hex request fingerprint. The caller owns deterministic canonicalization, authorization and the decision about which request fields define identity. Raw request content is not stored.
- Responses are copied and bounded by the configured limit, at most one MiB. The model also imposes a SQL Server state/response-length check constraint. Use the exact reviewed configured schema; do not remove its constraints. A completed snapshot from a store with a larger limit is rejected when replay exceeds this store's limit.
- Only `Completed` has cleanup eligibility, one positive retention interval after completion (maximum 365 days). `InProgress` and `Indeterminate` never expire, are never evicted and can accumulate without application reconciliation.
- Expired completed rows remain replayable until the authorized host explicitly calls `DeleteExpiredCompletedAsync`. That method deletes at most 1–10,000 expired completed rows per call and joins caller transactions. Removal makes those keys executable again; choosing that retention policy is an application responsibility. No worker or automatic cleanup is installed.

Native EF/SQL diagnostics are host-controlled. Keep `EnableSensitiveDataLogging` disabled and prevent parameter/response content from being captured by application logging, diagnostic subscribers, tracing or SQL infrastructure. Do not log stored responses. Protect database access, encryption-at-rest, backup custody and retention independently of this source-code license.

## Schema and migration

The default table is `MWTechIdempotency` in SQL Server's default schema. `ConfigureIdempotency(tableName, schema)` explicitly supports a caller-selected name/schema. The identity primary key, status/expiry index and state/one-MiB check constraint are required. See the [migration and rollback guide](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Idempotency.EntityFrameworkCore/0.1.0/docs/migration.html) for the exact persistence shape, tested generated migration and operational sequencing.

The package contains no `Database.Migrate`, `EnsureCreated`, schema creation or background cleanup call. The source SQL fixture used a freshly generated disposable local catalog, genuine independent connections and tested migration Up/Down/Up. Final exact-package qualification and its actual loaded DLL hashes are retained by the coordinated release report. No production migration or live external side effect was tested.

## Licensing and release

MWTech-owned source is MIT under `LICENSE.txt`; dependency licenses, native components, artwork and trademarks remain separate. Official EF Core/SqlClient dependencies and original notices must be retained. The direct `System.Security.Cryptography.Pkcs` 9.0.21 dependency lifts a vulnerable transitive version without advisory suppression.


