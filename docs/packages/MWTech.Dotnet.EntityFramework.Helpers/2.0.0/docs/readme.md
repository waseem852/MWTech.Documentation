# MWTech.Dotnet.EntityFramework.Helpers

Convenience helpers for **.NET 10 / EF Core 10**. The package does not supply domain authorization, tenant isolation, validation, concurrency policy or a database schema. Use the application's established configuration and secret management.

![Approved MWTech EF Helpers artwork](https://raw.githubusercontent.com/waseem852/MWTech.Branding/dbeaeb97366f062c53e6972a1b6186c044ff79c0/assets/nuget/MWTech.Dotnet.EntityFramework.Helpers/icon-512.png)

The approved 512px README artwork uses an immutable public branding commit. The product source repository remains private. Only the 128px package icon is packed; larger artwork remains in the dedicated branding repository.

## Installation and dependencies

Version **2.0.0** is a breaking release for net10.0 consumers. Install the exact published package; see [v2 migration](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.EntityFramework.Helpers/2.0.0/docs/migration-v2.html) and [release notes](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.EntityFramework.Helpers/2.0.0/docs/release-notes-v2.html) before upgrading. The published 1.x predecessor does not contain all v2 borrowed-context/paging APIs.

The package retains EF Core/SQL Server 10.0.7 and ASP.NET Core's shared framework, plus the targeted System.Security.Cryptography.Pkcs 9.0.21 servicing constraint. Additional database providers are consumer-owned. The SQLite native dependency in qualification is test-only and is not imposed on production consumers.

See the [MWTech-owned code license](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.EntityFramework.Helpers/2.0.0/license.html) and [third-party notices](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.EntityFramework.Helpers/2.0.0/third-party-notices.html) for the applicable code and dependency terms.

## Choose context ownership first

| Workflow | Contract |
| --- | --- |
| Independent read/write | `Repository<TEntity,T>(IDbContextFactory<T>)` owns and asynchronously disposes a new context per call. Reads materialize; only `AndSave` writes persist. |
| Staging/tracked edits/business transaction | `BorrowedContextRepository<TEntity,T>(T context)` uses the exact caller-owned context. The caller owns its scope, transaction and disposal. Native `DbContext` is also sufficient. |

**Factory staging and standalone SaveChangesAsync are removed in v2.** Migrate old Add/AddRange/Update/UpdateRange/Delete(entity/id/range) plus separate-save workflows to one borrowed or native context. No adapter silently converts staging into eager commits. A package update cannot recover previously omitted writes.

All three registration helpers default direct contexts to **Scoped** and reject explicit **Singleton** direct contexts. Explicit Transient direct contexts are supported. Never share a context across concurrent operations. Factory lifetime defaults to Singleton and can explicitly be Scoped or Transient; it controls the factory/options, not the contexts created for each factory call.

When enabled, factory/options/configuration lifetimes match the requested factory lifetime. Without a factory, options/configuration lifetime matches the requested direct lifetime. The helper registers the direct context first and configures options once, preserving the requested direct descriptor. Invalid lifetime enum values, Singleton direct contexts and pre-existing registrations for the same context, typed options, factory or options configuration throw before helper DI mutation. Register each context through one owner; compose further native configuration intentionally after the helper. Other context types can coexist.

The supplied options action is registered once and runs whenever native options instances are created according to that lifetime; it is not a promise that configuration runs only once for the whole application.

Singleton factory configuration must not depend on scoped state; tenant-specific configuration or scoped constructor dependencies require an explicitly Scoped factory. The helper validates its registration contract; it cannot prove arbitrary constructor dependency graphs or captured configuration state. Keep native scope/build validation enabled and resolve scoped services from scopes.

## Registration

```csharp
using Microsoft.AspNetCore.Builder;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using MWTech.Dotnet.EntityFramework.Helpers.Extensions;
using MWTech.Dotnet.EntityFramework.Helpers.Repository.Services;

var builder = WebApplication.CreateBuilder(args);
builder.AddSqlServerDbContext<MyDbContext>(
    configSectionName: "MyAppDb",
    dbContextLifeTime: ServiceLifetime.Scoped,
    factoryRequired: true,
    factoryLifeTime: ServiceLifetime.Scoped);
builder.Services.AddScoped<BorrowedContextRepository<Row, MyDbContext>>();

public sealed class MyDbContext(DbContextOptions<MyDbContext> options) : DbContext(options)
{
    public DbSet<Row> Rows => Set<Row>();
}
public sealed class Row
{
    public int Id { get; set; }
    public string Name { get; set; } = "";
}
```

Supply `MyAppDb:ConnectionString` through the existing secure configuration provider. The helper validates the section/key. `builder.AddDbContext<T>(optionsAction, ...)` and `builder.ConfigureEntityFramework<T>(optionsAction, ...)` are the existing custom-provider alternatives. Use a typed `DbContextOptions<TContext>` constructor for these helpers, especially when multiple context types share DI. Nongeneric shared-options injection follows native EF behavior and is outside this qualification; use native DI and custom configuration for other constructor patterns. Additional provider packages belong to the consuming app and must match its EF version; cross-provider parity is not implied.

## Staging and transactions

A complete scoped console workflow follows. The application supplies the connection through its existing secret-management provider (the environment variable is an example). Its schema must already exist; this example does not create or migrate a database. Failures propagate, disposing an uncommitted transaction rolls back, and the scope disposes the context.

```csharp
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using MWTech.Dotnet.EntityFramework.Helpers.Repository.Services;

var connection = Environment.GetEnvironmentVariable("MWD_SQL_CONNECTION")
    ?? throw new InvalidOperationException("Application database configuration is required.");
var services = new ServiceCollection();
services.AddDbContext<ExampleContext>(options => options.UseSqlServer(connection));
services.AddScoped<BorrowedContextRepository<ExampleRow, ExampleContext>>();
await using var provider = services.BuildServiceProvider(new ServiceProviderOptions
    { ValidateScopes = true, ValidateOnBuild = true });
await using var scope = provider.CreateAsyncScope();
var context = scope.ServiceProvider.GetRequiredService<ExampleContext>();
var rows = scope.ServiceProvider.GetRequiredService<BorrowedContextRepository<ExampleRow, ExampleContext>>();
var cancellationToken = CancellationToken.None; // supply the application's operation token
await using var transaction = await context.Database.BeginTransactionAsync(cancellationToken);
rows.Add(new ExampleRow { Name = "First" });
rows.Add(new ExampleRow { Name = "Second" });
await rows.SaveChangesAsync(cancellationToken);
await transaction.CommitAsync(cancellationToken);

public sealed class ExampleContext(DbContextOptions<ExampleContext> options) : DbContext(options)
{
    public DbSet<ExampleRow> Rows => Set<ExampleRow>();
}
public sealed class ExampleRow
{
    public int Id { get; set; }
    public string Name { get; set; } = "";
}
```

```csharp
// context is caller-owned; the repository never disposes it.
var rows = new BorrowedContextRepository<Row, MyDbContext>(context);
await using var transaction = await context.Database.BeginTransactionAsync(cancellationToken);
rows.Add(new Row { Name = "First" });
rows.Add(new Row { Name = "Second" });
await rows.SaveChangesAsync(cancellationToken);
await transaction.CommitAsync(cancellationToken);
```

`Add`, `AddRange`, `Update`, `UpdateRange`, `Remove` and `RemoveRange` stage native EF state without saving. Synchronous staging retains native value-generation behavior; use native `AddAsync` when a value generator requires async work. `SaveChangesAsync` saves **all pending context changes**, including work staged elsewhere. `GetByIdAsync(object?[] keyValues, token)` accepts composite keys in model order and returns null when missing. `Query(tracking:true)` explicitly tracks; `Query(false)` disables tracking. Queries remain deferred: enumerate before caller disposal.

For partial updates, query the authorized row with tracking and assign permitted fields before saving. Single-entity `Update` and factory `UpdateAndSaveAsync` mark all mapped scalar fields modified; omitted values can overwrite stored fields. Range update retains native graph semantics. These APIs do not authorize untrusted DTOs. Concurrency tokens, tenant filters, related graphs and domain validation remain application responsibilities.

Native transaction APIs are retained. No helper automatically commits, retries workflows, changes isolation or joins another context. For a retrying execution strategy, create the complete transaction inside its delegate as described in [EF connection resiliency](https://learn.microsoft.com/en-us/ef/core/miscellaneous/connection-resiliency). Replayable work and ambiguous commit recovery need application-specific design; missing acknowledgement is not proof that a financial operation did not execute.

## Projected bounded pages

```csharp
var page = await rows.Query(false)
    .Select(row => new { row.Id, row.Name })
    .OrderBy(row => row.Name).ThenBy(row => row.Id)
    .ToPageAsync(pageNumber: 1, pageSize: 50,
        includeTotalCount: true, cancellationToken: cancellationToken);
```

Supply a fully unique stable ordering. The API requires `IOrderedQueryable<TResult>` but cannot prove uniqueness. Project before paging to select needed columns. Page numbers start at 1; size is 1–1000; oversized offsets are rejected before I/O. Results are materialized. Default `includeTotalCount:false` performs one query and returns `TotalCount:null`; opting in runs count then page sequentially with cancellation passed to both. Count/page have no shared snapshot unless the caller's transaction/provider supplies it. Deep offsets can be expensive: use native keyset paging when appropriate. Existing `GetAllAsync` and SQL results remain unbounded for compatibility.

## Independent factory operations

The v2 `IRepository<TEntity,T>` retains materialized reads and independent `AndSave` methods and removes all eight ineffective staged/save members. Nullable missing-row results and concrete cancellation overloads are preserved. List/filter reads accept their existing arguments plus a final token; tokenless safe overloads use `CancellationToken.None`. Cancellation is provider dependent and does not prove a write did not commit.

`DeleteAndSaveAsync(object id)` finds/removes/saves with one owned context. Missing id retains `ArgumentNullException`; no domain not-found/no-op policy is introduced. Factory-read entities are detached after disposal; use an authorized complete replacement through `UpdateAndSaveAsync`, or a tracked caller-owned workflow for permitted partial changes.

Both SQL helpers take `FormattableString` and materialize native `Database.SqlQuery<TU>` via `ToListAsync` before disposal. Preserve interpolated value parameters; never assemble SQL from untrusted text. The dynamic helper returns typed TU objects through its historical `IEnumerable<dynamic>` shape, not arbitrary dynamic columns. It no longer exposes IQueryable: SQL failures occur during the awaited call. Old consumer casts/composition require migration.

## Migrations

Existing `MigrateDatabase<T>`, `MigrateDatabaseAsync<T>`, `MigrateDatabaseWithRetry<T>`, `MigrateDatabaseIf<T>`, and `MigrateAndSeedDatabase<T>` resolve a context from a DI scope. Use the v2 Scoped direct registration or appropriate native scoped ownership. Async migration accepts `(ILogger? logger, CancellationToken cancellationToken)` and asynchronously disposes its scope.

`maxRetries` means **total attempts**, default 3. Values below 1 and negative `delaySeconds` throw before context resolution. The synchronous retry helper still blocks, catches all exceptions and reuses its resolved context; it is not a provider execution strategy. Prefer reviewed deployment tooling for production migrations. Seed callbacks own their save/idempotency. Migration permissions, retries, schema rollback and seed failure require application qualification.

## Qualification and release

Applications qualify retries, commit ambiguity, provider migrations, production workloads and external providers separately. The published package targets .NET 10.
