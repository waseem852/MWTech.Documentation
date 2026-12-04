# EF Helpers 2.0.0 migration

Version 2.0.0 is an intentional source and binary break. Rebuild and test callers against the complete v2 dependency closure; replacing only the old DLL or redirecting old calls does not supply the removed contract. No database schema migration is introduced by these helper changes.

Code and dependency terms: [MWTech-owned code license](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.EntityFramework.Helpers/2.0.0/license.html), [third-party notices](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.EntityFramework.Helpers/2.0.0/third-party-notices.html).

## Removed factory API

The following members are removed from both `IRepository<TEntity,T>` and `Repository<TEntity,T>`:

- `Task<TEntity> AddAsync(TEntity entity)`
- `Task AddRangeAsync(IEnumerable<TEntity> entities)`
- `Task UpdateAsync(TEntity entity)`
- `Task UpdateRangeAsync(IEnumerable<TEntity> entities)`
- `Task DeleteAsync(TEntity entity)`
- `Task DeleteAsync(object id)`
- `Task DeleteRangeAsync(IEnumerable<TEntity> entities)`
- `Task SaveChangesAsync()`

Each 1.x factory call owned a separate context, so staging was discarded before an unrelated SaveChanges call. V2 removes the false workflow instead of introducing an adapter that auto-saves or retains hidden context state. Existing `AndSave` operations and materialized reads, including concrete cancellation overloads, remain.

Historical code below must be migrated; it intentionally does not compile against v2:

```csharp
await factoryRepository.AddAsync(first);
await factoryRepository.AddAsync(second);
await factoryRepository.SaveChangesAsync();
```

## One caller-owned context

For staged mutations, use one native scoped context or the borrowed helper. Keep it alive through every query, stage, save and transaction. Dispose only at its owner; the helper does not dispose it.

```csharp
var rows = new BorrowedContextRepository<Row, MyDbContext>(context);
rows.Add(first);
rows.Add(second);
await rows.SaveChangesAsync(cancellationToken);
```

Equivalent native code is sufficient:

```csharp
context.Set<Row>().AddRange(first, second);
await context.SaveChangesAsync(cancellationToken);
```

For an explicit multi-step transaction, use that same context and an explicit commit:

```csharp
await using var transaction = await context.Database.BeginTransactionAsync(cancellationToken);
var rows = new BorrowedContextRepository<Row, MyDbContext>(context);
rows.Add(first);
await rows.SaveChangesAsync(cancellationToken);
rows.Add(second);
await rows.SaveChangesAsync(cancellationToken);
await transaction.CommitAsync(cancellationToken);
```

An application can explicitly roll back saved changes before commit:

```csharp
await using var transaction = await context.Database.BeginTransactionAsync(cancellationToken);
var rows = new BorrowedContextRepository<Row, MyDbContext>(context);
rows.Add(first);
await rows.SaveChangesAsync(cancellationToken);
await transaction.RollbackAsync(cancellationToken);
```

Failure before commit propagates and uncommitted transaction disposal attempts rollback. Do not swallow the error or assume an unacknowledged commit rolled back. Provider execution strategies require the entire explicit transaction inside the retry delegate; replay/idempotency and commit verification remain application responsibilities. No helper retries business workflows.

The helper does not reset the change tracker after rollback or a failed save. End the owned scope/context and start the next workflow with a fresh context, or explicitly reconcile tracker state in application code.

For deletion by id, choose the application's missing-row policy explicitly:

```csharp
var rows = new BorrowedContextRepository<Row, MyDbContext>(context);
var row = await rows.GetByIdAsync(new object?[] { id }, cancellationToken)
    ?? throw new KeyNotFoundException("Row not found.");
rows.Remove(row);
await rows.SaveChangesAsync(cancellationToken);
```

For partial updates, query the authorized tracked row, assign permitted fields, then save the same context. Do not replace a trusted full entity with a partial untrusted DTO. Factory `UpdateAndSaveAsync` and borrowed `Update` retain full scalar replacement; range updates retain native graph semantics.

## Independent factory writes

When each operation is intentionally independent, keep the factory repository's saved methods:

```csharp
var repository = new Repository<Row, MyDbContext>(contextFactory);
await repository.AddAndSaveAsync(first, cancellationToken);
await repository.AddAndSaveAsync(second, cancellationToken);
```

These calls have separate contexts and commit boundaries; they are not the atomic equivalent of the two-row transactional example. Factory read results are materialized and detached after disposal. Use a caller-owned tracked workflow for read/edit/save.

## Direct DI and factory registration

All three helper methods now default direct contexts to Scoped:

- `builder.ConfigureEntityFramework<T>(optionsAction, ...)`
- `builder.AddDbContext<T>(optionsAction, ...)`
- `builder.AddSqlServerDbContext<T>(configSectionName, ...)`

Explicit Singleton direct contexts are rejected; explicit Transient direct contexts are supported. Singleton factories remain supported and default, provided configuration and constructor dependencies permit root ownership. Scoped factories are appropriate when configuration or context constructors use scoped services.

```csharp
builder.AddSqlServerDbContext<MyDbContext>(
    configSectionName: "MyAppDb",
    dbContextLifeTime: ServiceLifetime.Scoped,
    factoryRequired: true,
    factoryLifeTime: ServiceLifetime.Scoped);
builder.Services.AddScoped<BorrowedContextRepository<Row, MyDbContext>>();
```

To register only the direct scoped context:

```csharp
builder.AddSqlServerDbContext<MyDbContext>(
    configSectionName: "MyAppDb",
    factoryRequired: false);
```

Use `DbContextOptions<MyDbContext>` in its constructor. The helper rejects invalid lifetime values and pre-existing registrations for the same context, typed options, factory or options configuration before DI mutation. Existing context registrations must be removed or replaced at their owning application composition root before calling this helper, not silently overwritten by the library. Further native configuration after the helper remains caller-owned.

Options/configuration lifetime follows the factory when enabled and the direct context when disabled. A Scoped direct descriptor is the same instance within its scope and independent across scopes. A Transient direct descriptor creates a new context on each resolution; it does not provide a shared staged workflow across separate injections. Every factory call creates an owned context regardless of factory service lifetime.

Keep `ValidateScopes` and `ValidateOnBuild` enabled. The helper does not inspect arbitrary constructor graphs or captured state; singleton factories with scoped dependencies must migrate to an appropriately scoped factory. Resolve scoped services through scopes and dispose factory-created contexts explicitly.

Old compiled optional arguments can still carry the previous Singleton direct default; v2 rejects that value. Recompilation binds the new Scoped default. Inventory explicit lifetime arguments, duplicate native registrations, repository interface implementations, and every call to a removed member.

## Verification and rollout

Compile affected consumers and execute staged-save/rollback, cancellation, concurrency and DI lifetime fixtures against the actual v2 package. Qualify provider migrations, deployment, real workload concurrency and lost-commit recovery separately.

Downgrading the package does not reconstruct omitted writes or overwritten fields. Recover those only from authoritative application records/backups. This migration introduces no automatic data rewrite or database rollback.
